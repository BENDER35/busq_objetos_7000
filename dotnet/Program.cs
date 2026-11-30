using System.Globalization;
using System.Text;
using System.Text.Encodings.Web;
using System.Text.Json;
using System.Text.RegularExpressions;
using System.Web;

namespace BuscadorObjetos;

internal sealed record Tienda(string Id, string Nombre, string Tipo, string Pais, string Moneda, string Plantilla);

internal sealed record Resultado(
    string TiendaId,
    string Tienda,
    string Titulo,
    string Url,
    double? Precio,
    string Moneda,
    string? Marca,
    string? Categoria,
    string Fuente
);

internal sealed class Opciones
{
    public string Consulta { get; set; } = "producto";
    public string Tiendas { get; set; } = "";
    public bool ListarTiendas { get; set; }
    public double? MaxPrecio { get; set; }
    public double? MinPrecio { get; set; }
    public string? Marca { get; set; }
    public string? Categoria { get; set; }
    public int Limite { get; set; } = 0;
    public bool Demo { get; set; }
    public bool Json { get; set; }
    public bool Csv { get; set; }
    public bool Html { get; set; }
    public string Salida { get; set; } = "resultados";
    public double Timeout { get; set; } = 15;
    public double Delay { get; set; } = 1;
    public bool NoRobots { get; set; }
    public string UserAgent { get; set; } = "busq-objetos/1.0.0 (+https://github.com/BENDER35/busq_objetos_7000)";
    public bool Verbose { get; set; }
}

internal static class Program
{
    private const string Version = "1.0.0";

    private static readonly Tienda[] Catalogo =
    [
        new("carrefour", "Carrefour", "hipermercado", "ES", "EUR", "https://www.carrefour.es/supermercado/buscar/?q={q}"),
        new("hipercor", "Hipercor", "hipermercado", "ES", "EUR", "https://www.hipercor.es/buscar/?q={q}"),
        new("elcorteingles", "El Corte Inglés", "grandes almacenes", "ES", "EUR", "https://www.elcorteingles.es/buscar/?q={q}"),
        new("alcampo", "Alcampo", "hipermercado", "ES", "EUR", "https://www.alcampo.es/buscar/?query={q}"),
        new("eroski", "Eroski", "supermercado", "ES", "EUR", "https://www.eroski.es/buscar/?q={q}"),
        new("dia", "DIA", "supermercado", "ES", "EUR", "https://www.dia.es/buscar?q={q}"),
        new("lidl", "Lidl", "supermercado", "ES", "EUR", "https://www.lidl.es/es/buscar.htm?keyword={q}"),
        new("aldi", "Aldi", "supermercado", "ES", "EUR", "https://www.aldi.es/buscar.html?query={q}"),
        new("mediamarkt", "MediaMarkt", "tienda especializada", "ES", "EUR", "https://www.mediamarkt.es/es/search.html?query={q}"),
        new("fnac", "Fnac", "tienda especializada", "ES", "EUR", "https://www.fnac.es/ResultadosBusqueda?dpt=&s={q}"),
        new("worten", "Worten", "tienda especializada", "ES", "EUR", "https://www.worten.es/buscar?term={q}"),
        new("pccomponentes", "PCComponentes", "tienda especializada", "ES", "EUR", "https://www.pccomponentes.com/buscar?query={q}"),
        new("amazon_es", "Amazon.es", "tienda online", "ES", "EUR", "https://www.amazon.es/s?k={q}"),
        new("aliexpress", "AliExpress ES", "tienda online", "ES", "EUR", "https://es.aliexpress.com/w/wholesale-{q}.html"),
        new("ebay_es", "eBay ES", "tienda online", "ES", "EUR", "https://www.ebay.es/sch/i.html?_nkw={q}"),
        new("ikea_es", "IKEA ES", "grandes almacenes", "ES", "EUR", "https://www.ikea.com/es/es/search/?q={q}"),
    ];

    private static readonly (string Id, string Titulo, double Precio, string? Marca, string? Categoria)[] Demo =
    [
        ("carrefour", "Nevera Samsung RB37 200 L No Frost", 429.90, "Samsung", "Electrodomésticos"),
        ("carrefour", "Zapatillas Nike Air Max 90 talla 42", 119.00, "Nike", "Moda"),
        ("hipercor", "Smart TV LG 55 pulgadas 4K UHD", 549.00, "LG", "Electrónica"),
        ("elcorteingles", "Portátil Lenovo IdeaPad 15.6 16 GB", 699.00, "Lenovo", "Informática"),
        ("alcampo", "Cafetera DeLonghi Dedica Acero", 189.00, "DeLonghi", "Hogar"),
        ("eroski", "Auriculares Sony WH-1000XM5", 299.00, "Sony", "Electrónica"),
        ("dia", "Silla de escritorio plegable madera", 79.00, null, "Hogar"),
        ("lidl", "Bicicleta eléctrica urbana 250 W", 999.00, "Silverback", "Deporte"),
        ("aldi", "Freidora de aire 5.5 L digital", 99.00, "Amica", "Hogar"),
        ("mediamarkt", "Teléfono móvil Samsung Galaxy S25 256 GB", 899.00, "Samsung", "Telefonía"),
        ("fnac", "Cámara Fujifilm X-T30 II", 849.00, "Fujifilm", "Fotografía"),
        ("worten", "Aspiradora Dyson V12 Detect Slim", 599.00, "Dyson", "Hogar"),
        ("pccomponentes", "Teclado mecánico Logitech G Pro X", 129.00, "Logitech", "Informática"),
        ("amazon_es", "Libro El Quijote edición ilustrada", 24.90, null, "Libros"),
        ("aliexpress", "Reloj inteligente Xiaomi Redmi Watch", 49.00, "Xiaomi", "Electrónica"),
        ("ebay_es", "Guitarra acústica Yamaha F310 reacondicionada", 89.00, "Yamaha", "Música"),
        ("ikea_es", "Estantería KALLAX 4 compartimentos", 69.00, "IKEA", "Hogar"),
    ];

    private static readonly Regex JsonLdRegex = new(
        @"<script[^>]*type=['""]application/ld\+json['""][^>]*>(.*?)</script>",
        RegexOptions.IgnoreCase | RegexOptions.Singleline | RegexOptions.Compiled);

    private static readonly Regex AnclaRegex = new(
        @"<a\b[^>]*href=['""]([^'""]+)['""][^>]*>(.*?)</a>",
        RegexOptions.IgnoreCase | RegexOptions.Singleline | RegexOptions.Compiled);

    private static readonly Regex EtiquetaRegex = new(@"<[^>]+>", RegexOptions.Compiled);
    private static readonly Regex PrecioRegex = new(@"(?<!\w)\d{1,3}(?:[.\s]\d{3})*(?:[.,]\d{2})|\d+[.,]\d{2}", RegexOptions.Compiled);
    private static readonly Regex HrefNoProductoRegex = new(@"^(?:#|javascript:|mailto:|tel:)", RegexOptions.IgnoreCase | RegexOptions.Compiled);
    private static readonly Regex ParametroLimpiezaRegex = new(@"[?&](utm_\w+|ref|fbclid|gclid|spm)=[^&]*", RegexOptions.IgnoreCase | RegexOptions.Compiled);

    private static async Task<int> Main(string[] args)
    {
        if (args.Length == 0 || args.Contains("--help") || args.Contains("-h"))
        {
            MostrarAyuda();
            return 0;
        }

        var opciones = new Opciones();
        if (!LeerArgumentos(args, opciones, out int error))
            return error;

        if (opciones.ListarTiendas)
        {
            Console.WriteLine($"{"ID",-16} {"TIENDA",-20} {"TIPO",-20} {"PAÍS",-5} URL");
            Console.WriteLine(new string('-', 110));
            foreach (var tienda in Catalogo)
                Console.WriteLine($"{tienda.Id,-16} {tienda.Nombre,-20} {tienda.Tipo,-20} {tienda.Pais,-5} {tienda.Plantilla}");
            return 0;
        }

        var ids = opciones.Tiendas.Split(',', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries).ToHashSet(StringComparer.OrdinalIgnoreCase);
        var seleccionadas = Catalogo.Where(t => ids.Count == 0 || ids.Contains(t.Id)).ToArray();
        var desconocidas = ids.Except(seleccionadas.Select(t => t.Id), StringComparer.OrdinalIgnoreCase).ToArray();
        if (desconocidas.Length > 0)
            Console.Error.WriteLine($"Aviso: ids desconocidos: {string.Join(", ", desconocidas)}. Usa --listar-tiendas.");
        if (ids.Count > 0 && seleccionadas.Length == 0)
        {
            Console.Error.WriteLine("Error: ninguna tienda válida seleccionada.");
            return 2;
        }

        List<Resultado> resultados = opciones.Demo
            ? ResultadosDemo(ids).ToList()
            : await BuscarEnTiendasAsync(seleccionadas, opciones);

        resultados = Filtrar(resultados, opciones);
        Console.Error.WriteLine($"{resultados.Count} resultados");
        Guardar(resultados, opciones);
        ImprimirTabla(resultados);
        return 0;
    }

    private static bool LeerArgumentos(string[] args, Opciones o, out int error)
    {
        error = 0;
        for (int i = 0; i < args.Length; i++)
        {
            string arg = args[i];
            double? valorNum;
            switch (arg)
            {
                case "-q":
                case "--query":
                    o.Consulta = Siguiente(args, ref i) ?? o.Consulta;
                    break;
                case "--tiendas": o.Tiendas = Siguiente(args, ref i) ?? ""; break;
                case "--listar-tiendas": o.ListarTiendas = true; break;
                case "--max-precio":
                    valorNum = Numero(Siguiente(args, ref i));
                    if (valorNum is null) { error = 2; return false; }
                    o.MaxPrecio = valorNum;
                    break;
                case "--min-precio":
                    valorNum = Numero(Siguiente(args, ref i));
                    if (valorNum is null) { error = 2; return false; }
                    o.MinPrecio = valorNum;
                    break;
                case "--marca": o.Marca = Siguiente(args, ref i); break;
                case "--categoria": o.Categoria = Siguiente(args, ref i); break;
                case "--limite":
                    if (!int.TryParse(Siguiente(args, ref i), out int limite)) { error = 2; return false; }
                    o.Limite = limite;
                    break;
                case "--demo": o.Demo = true; break;
                case "--json": o.Json = true; break;
                case "--csv": o.Csv = true; break;
                case "--html": o.Html = true; break;
                case "--salida": o.Salida = Siguiente(args, ref i) ?? o.Salida; break;
                case "--timeout":
                    valorNum = Numero(Siguiente(args, ref i));
                    if (valorNum is null) { error = 2; return false; }
                    o.Timeout = valorNum.Value;
                    break;
                case "--delay":
                    valorNum = Numero(Siguiente(args, ref i));
                    if (valorNum is null) { error = 2; return false; }
                    o.Delay = valorNum.Value;
                    break;
                case "--no-robots": o.NoRobots = true; break;
                case "--user-agent": o.UserAgent = Siguiente(args, ref i) ?? o.UserAgent; break;
                case "-v":
                case "--verbose": o.Verbose = true; break;
                case "--version":
                    Console.WriteLine($"buscar-objetos {Version}");
                    error = 0;
                    return false;
                default:
                    Console.Error.WriteLine($"Opción desconocida: {arg}. Usa --help.");
                    error = 2;
                    return false;
            }
        }
        return true;
    }

    private static string? Siguiente(string[] args, ref int indice) =>
        indice + 1 < args.Length ? args[++indice] : null;

    private static double? Numero(string? texto) =>
        double.TryParse(texto, NumberStyles.Float, CultureInfo.InvariantCulture, out double valor) ? valor : null;

    private static void MostrarAyuda()
    {
        Console.WriteLine($"""
            Buscador de productos v{Version} (.NET)

            Uso:
              dotnet run --project dotnet -- --demo --json
              dotnet run --project dotnet -- -q "zapatillas" --max-precio 100 --csv

            Opciones:
              -q, --query TEXTO   Texto a buscar (por defecto: producto)
                  --tiendas IDS   Ids separados por comas; por defecto todas
                  --listar-tiendas Muestra el catálogo y sale
                  --max-precio N  Precio máximo
                  --min-precio N  Precio mínimo
                  --marca TEXTO   Filtro por marca
                  --categoria TEXTO Filtro por categoría
                  --limite N      Número máximo de resultados (0 = sin límite)
                  --demo          Datos de ejemplo, sin red
                  --json --csv --html   Exportar archivos
                  --salida RUTA   Prefijo de salida (por defecto: resultados)
                  --timeout N     Segundos por petición
                  --delay N       Segundos entre tiendas
                  --no-robots     No consultar robots.txt
                  --user-agent UA User-Agent personalizado
              -v, --verbose       Más información
                  --version       Versión del programa
            """);
    }

    private static async Task<List<Resultado>> BuscarEnTiendasAsync(Tienda[] tiendas, Opciones opciones)
    {
        using var cliente = new HttpClient
        {
            Timeout = TimeSpan.FromSeconds(Math.Max(1, opciones.Timeout)),
        };
        cliente.DefaultRequestHeaders.Add("User-Agent", opciones.UserAgent);
        cliente.DefaultRequestHeaders.Add("Accept-Language", "es-ES,es;q=0.9,en;q=0.8");

        var robots = new Dictionary<string, string[]>(StringComparer.OrdinalIgnoreCase);
        var resultados = new List<Resultado>();

        for (int indice = 0; indice < tiendas.Length; indice++)
        {
            var tienda = tiendas[indice];
            if (indice > 0 && opciones.Delay > 0)
                await Task.Delay(TimeSpan.FromSeconds(opciones.Delay));
            string url = tienda.Plantilla.Replace("{q}", Uri.EscapeDataString(opciones.Consulta));

            try
            {
                if (!opciones.NoRobots && !await RobotsPermiteAsync(cliente, url, opciones.UserAgent, robots))
                {
                    Console.Error.WriteLine($"[omitida] {tienda.Nombre}: robots.txt no permite la búsqueda");
                    continue;
                }

                string html = await cliente.GetStringAsync(url);
                var encontrados = ResultadosJsonLd(html, tienda).ToList();
                if (encontrados.Count == 0)
                    encontrados = ResultadosTexto(html, tienda);
                Console.Error.WriteLine($"[ok] {tienda.Nombre}: {encontrados.Count} resultados");
                resultados.AddRange(encontrados);
            }
            catch (Exception ex)
            {
                Console.Error.WriteLine($"[aviso] {tienda.Nombre}: {ex.GetType().Name}: {ex.Message}");
            }
        }
        return resultados;
    }

    private static async Task<bool> RobotsPermiteAsync(
        HttpClient cliente,
        string url,
        string userAgent,
        Dictionary<string, string[]> cache)
    {
        var uri = new Uri(url);
        string baseUrl = $"{uri.Scheme}://{uri.Authority}";
        if (!cache.TryGetValue(baseUrl, out var lineas))
        {
            try
            {
                lineas = (await cliente.GetStringAsync(baseUrl + "/robots.txt")).Split('\n');
            }
            catch (Exception)
            {
                lineas = [];
            }
            cache[baseUrl] = lineas;
        }

        bool bloqueActivo = false;
        foreach (string lineaCruda in lineas)
        {
            string linea = lineaCruda.Split('#')[0].Trim();
            int separador = linea.IndexOf(':');
            if (separador < 0) continue;
            string clave = linea[..separador].Trim().ToLowerInvariant();
            string valor = linea[(separador + 1)..].Trim();
            if (clave == "user-agent")
                bloqueActivo = valor == "*" || userAgent.Contains(valor, StringComparison.OrdinalIgnoreCase);
            if (bloqueActivo && clave == "disallow" && valor.Length > 0 && uri.AbsolutePath.StartsWith(valor, StringComparison.OrdinalIgnoreCase))
                return false;
        }
        return true;
    }

    private static IEnumerable<Resultado> ResultadosJsonLd(string html, Tienda tienda)
    {
        foreach (Match coincidencia in JsonLdRegex.Matches(html))
        {
            JsonDocument documento;
            try { documento = JsonDocument.Parse(coincidencia.Groups[1].Value); }
            catch (JsonException) { continue; }

            using (documento)
            {
                foreach (var objeto in Iterar(documento.RootElement))
                {
                    if (!EsProducto(objeto)) continue;
                    string titulo = LimpiarEspacios(Texto(objeto, "name") ?? Texto(objeto, "title") ?? "");
                    if (titulo.Length == 0) continue;

                    var ofertas = Obtener(objeto, "offers");
                    var oferta = ofertas.ValueKind == JsonValueKind.Array
                        ? ofertas.EnumerateArray().FirstOrDefault()
                        : ofertas;
                    double? precio = PrecioDe(oferta);
                    string moneda = Texto(oferta, "priceCurrency") ?? tienda.Moneda;
                    string url = Texto(objeto, "url") ?? Texto(oferta, "url") ?? "";
                    string? categoria = Texto(objeto, "category") ?? NombreDe(objeto, "category");
                    yield return new Resultado(
                        tienda.Id, tienda.Nombre, titulo, url, precio, moneda,
                        NombreDe(objeto, "brand"), categoria, "json-ld");
                }
            }
        }
    }

    private static IEnumerable<JsonElement> Iterar(JsonElement nodo)
    {
        yield return nodo;
        if (nodo.ValueKind == JsonValueKind.Array)
            foreach (var hijo in nodo.EnumerateArray())
                foreach (var resultado in Iterar(hijo)) yield return resultado;
        else if (nodo.ValueKind == JsonValueKind.Object)
            foreach (var propiedad in nodo.EnumerateObject())
                foreach (var resultado in Iterar(propiedad.Value)) yield return resultado;
    }

    private static bool EsProducto(JsonElement elemento)
    {
        if (elemento.ValueKind != JsonValueKind.Object) return false;
        if (elemento.TryGetProperty("@type", out var tipos))
        {
            IEnumerable<JsonElement> lista = tipos.ValueKind == JsonValueKind.Array
                ? tipos.EnumerateArray()
                : new[] { tipos };
            foreach (var tipo in lista)
            {
                string nombre = tipo.ToString().ToLowerInvariant();
                if (nombre is "product" or "productgroup") return true;
            }
        }
        return Obtener(elemento, "name").ValueKind != JsonValueKind.Undefined
            && Obtener(elemento, "offers").ValueKind != JsonValueKind.Undefined;
    }

    private static JsonElement Obtener(JsonElement elemento, string propiedad) =>
        elemento.ValueKind == JsonValueKind.Object && elemento.TryGetProperty(propiedad, out var valor)
            ? valor
            : default;

    private static string? Texto(JsonElement elemento, string propiedad)
    {
        var valor = Obtener(elemento, propiedad);
        return valor.ValueKind is JsonValueKind.String or JsonValueKind.Number ? valor.ToString() : null;
    }

    private static string? NombreDe(JsonElement elemento, string propiedad)
    {
        var valor = Obtener(elemento, propiedad);
        if (valor.ValueKind is JsonValueKind.String or JsonValueKind.Number) return valor.ToString();
        return Texto(valor, "name");
    }

    private static double? PrecioDe(JsonElement elemento)
    {
        if (elemento.ValueKind is JsonValueKind.Number or JsonValueKind.String)
            return NormalizarPrecio(elemento.ToString());
        foreach (string propiedad in new[] { "price", "lowPrice", "priceSpecification" })
        {
            var valor = Obtener(elemento, propiedad);
            if (valor.ValueKind == JsonValueKind.Undefined) continue;
            double? resultado = PrecioDe(valor);
            if (resultado is not null) return resultado;
        }
        return null;
    }

    private static List<Resultado> ResultadosTexto(string html, Tienda tienda, int limite = 100)
    {
        var resultados = new List<Resultado>();
        Uri baseUri = new("https://" + tienda.Plantilla.Split('/')[2], UriKind.Absolute);
        foreach (Match coincidencia in AnclaRegex.Matches(html))
        {
            if (resultados.Count >= limite) break;
            string href = coincidencia.Groups[1].Value.Trim();
            if (HrefNoProductoRegex.IsMatch(href)) continue;
            string titulo = LimpiarEspacios(EtiquetaRegex.Replace(coincidencia.Groups[2].Value, " "));
            if (titulo.Length < 12) continue;
            int desde = Math.Min(coincidencia.Index + coincidencia.Length, html.Length);
            string contexto = html.Substring(desde, Math.Min(1600, html.Length - desde));
            var precioMatch = PrecioRegex.Match(contexto);
            if (!precioMatch.Success) continue;
            string url = new Uri(baseUri, coincidencia.Groups[1].Value).ToString().Split('#')[0];
            resultados.Add(new Resultado(
                tienda.Id, tienda.Nombre, titulo[..Math.Min(180, titulo.Length)], url,
                NormalizarPrecio(precioMatch.Value), tienda.Moneda, null, null, "texto"));
        }
        return resultados;
    }

    private static List<Resultado> ResultadosDemo(HashSet<string> ids)
    {
        var porId = Catalogo.ToDictionary(t => t.Id);
        string fecha = DateTime.UtcNow.ToString("yyyy-MM-dd'T'HH:mm:ss", CultureInfo.InvariantCulture) + "+00:00";
        return Demo
            .Where(d => ids.Count == 0 || ids.Contains(d.Id))
            .Select(d =>
            {
                var tienda = porId[d.Id];
                return new Resultado(
                    tienda.Id, tienda.Nombre, d.Titulo,
                    $"https://ejemplo.local/{tienda.Id}/{Uri.EscapeDataString(d.Titulo)}?fecha={fecha}",
                    d.Precio, tienda.Moneda, d.Marca, d.Categoria, "demo");
            })
            .ToList();
    }

    private static string LimpiarEspacios(string texto) =>
        Regex.Replace(HttpUtility.HtmlDecode(texto ?? ""), @"\s+", " ").Trim();

    private static double? NormalizarPrecio(string? texto)
    {
        if (string.IsNullOrWhiteSpace(texto)) return null;
        string limpio = Regex.Replace(texto.Replace("\u00a0", " "), @"(?i)(eur|euros?|€)", "");
        limpio = Regex.Replace(limpio, @"[^0-9.,]", "");
        if (limpio.Length == 0) return null;
        bool punto = limpio.Contains('.'), coma = limpio.Contains(',');
        if (punto && coma)
        {
            char decimalSep = limpio.LastIndexOf(',') > limpio.LastIndexOf('.') ? ',' : '.';
            limpio = limpio.Replace(decimalSep == ',' ? "." : ",", "").Replace(decimalSep, '.');
        }
        else if (coma || punto)
        {
            char sep = coma ? ',' : '.';
            var partes = limpio.Split(sep);
            limpio = partes[^1].Length == 2 ? string.Join('.', partes) : string.Concat(partes);
        }
        return double.TryParse(limpio, NumberStyles.Float, CultureInfo.InvariantCulture, out double valor)
            ? Math.Round(valor, 2)
            : null;
    }

    private static string Normalizar(string texto)
    {
        string forma = texto.Normalize(NormalizationForm.FormD);
        var sb = new StringBuilder();
        foreach (char c in forma)
            if (CharUnicodeInfo.GetUnicodeCategory(c) != UnicodeCategory.NonSpacingMark) sb.Append(c);
        return sb.ToString().ToLowerInvariant();
    }

    private static string Clave(Resultado resultado)
    {
        string url = ParametroLimpiezaRegex.Replace(resultado.Url, "").TrimEnd('/', '?', '&');
        return url.Length > 0 && !url.Contains("ejemplo.local")
            ? Normalizar(url)
            : Normalizar($"{resultado.TiendaId}|{resultado.Titulo}|{resultado.Precio}");
    }

    private static List<Resultado> Filtrar(List<Resultado> resultados, Opciones opciones)
    {
        var vistos = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        var filtrados = new List<Resultado>();
        string? marcaNorm = opciones.Marca is null ? null : Normalizar(opciones.Marca);
        string? categoriaNorm = opciones.Categoria is null ? null : Normalizar(opciones.Categoria);
        foreach (var resultado in resultados)
        {
            string clave = Clave(resultado);
            if (!vistos.Add(clave)) continue;
            if (opciones.MaxPrecio is not null && (resultado.Precio is null || resultado.Precio > opciones.MaxPrecio)) continue;
            if (opciones.MinPrecio is not null && (resultado.Precio is null || resultado.Precio < opciones.MinPrecio)) continue;
            if (marcaNorm is not null && !Normalizar($"{resultado.Marca} {resultado.Titulo}").Contains(marcaNorm)) continue;
            if (categoriaNorm is not null && !Normalizar($"{resultado.Categoria} {resultado.Titulo}").Contains(categoriaNorm)) continue;
            filtrados.Add(resultado);
        }
        filtrados = filtrados
            .OrderBy(r => r.Precio is null)
            .ThenBy(r => r.Precio ?? 0)
            .ThenBy(r => r.Titulo, StringComparer.Ordinal)
            .ToList();
        return opciones.Limite > 0 ? filtrados.Take(opciones.Limite).ToList() : filtrados;
    }

    private static void Guardar(List<Resultado> resultados, Opciones opciones)
    {
        string ruta = opciones.Salida;
        string directorio = Path.GetDirectoryName(Path.GetFullPath(ruta)) ?? ".";
        Directory.CreateDirectory(directorio);

        if (opciones.Json)
        {
            string destino = Path.ChangeExtension(ruta, ".json");
            File.WriteAllText(destino, JsonSerializer.Serialize(resultados, new JsonSerializerOptions
            {
                WriteIndented = true,
                PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower,
                Encoder = JavaScriptEncoder.UnsafeRelaxedJsonEscaping,
            }), new UTF8Encoding(encoderShouldEmitUTF8Identifier: false));
            Console.Error.WriteLine($"Guardado: {destino}");
        }
        if (opciones.Csv)
        {
            string destino = Path.ChangeExtension(ruta, ".csv");
            var lineas = new List<string> { "tienda_id,tienda,titulo,url,precio,moneda,marca,categoria,fuente" };
            foreach (var r in resultados)
                lineas.Add(string.Join(',', new[]
                {
                    Csv(r.TiendaId), Csv(r.Tienda), Csv(r.Titulo), Csv(r.Url),
                    r.Precio?.ToString("0.0", CultureInfo.InvariantCulture) ?? "",
                    Csv(r.Moneda), Csv(r.Marca ?? ""), Csv(r.Categoria ?? ""), Csv(r.Fuente),
                }));
            File.WriteAllText(destino, string.Join("\r\n", lineas), new UTF8Encoding(encoderShouldEmitUTF8Identifier: false));
            Console.Error.WriteLine($"Guardado: {destino}");
        }
        if (opciones.Html)
        {
            string destino = Path.ChangeExtension(ruta, ".html");
            string cabecera = "<tr><th>Tienda</th><th>Precio</th><th>Marca</th><th>Categoría</th><th>Título</th></tr>";
            var filas = resultados.Select(r =>
                $"<tr><td>{HttpUtility.HtmlEncode(r.Tienda)}</td><td>{(r.Precio is null ? "s/precio" : $"{r.Precio:0.00} {r.Moneda}")}</td>" +
                $"<td>{HttpUtility.HtmlEncode(r.Marca ?? "-")}</td><td>{HttpUtility.HtmlEncode(r.Categoria ?? "-")}</td>" +
                $"<td>{HttpUtility.HtmlEncode(r.Titulo)}</td></tr>");
            File.WriteAllText(destino,
                "<!doctype html><html lang='es'><meta charset='utf-8'><title>Productos</title>" +
                "<style>body{font-family:system-ui}table{border-collapse:collapse}td,th{border:1px solid #ccc;padding:6px}</style>" +
                $"<h1>Resultados de productos</h1><table>{cabecera}{string.Join("", filas)}</table></html>",
                new UTF8Encoding(encoderShouldEmitUTF8Identifier: false));
            Console.Error.WriteLine($"Guardado: {destino}");
        }
    }

    private static string Csv(string valor) =>
        valor.Contains(',') || valor.Contains('"') || valor.Contains('\n')
            ? "\"" + valor.Replace("\"", "\"\"") + "\""
            : valor;

    private static void ImprimirTabla(List<Resultado> resultados)
    {
        if (resultados.Count == 0)
        {
            Console.WriteLine("Sin resultados. Prueba con --demo o revisa los filtros.");
            return;
        }
        Console.WriteLine($"{"TIENDA",-18} {"PRECIO",10} {"MARCA",14} {"CATEGORÍA",16} TÍTULO");
        Console.WriteLine(new string('-', 110));
        foreach (var r in resultados)
        {
            string precio = r.Precio is null ? "s/precio" : $"{r.Precio.Value.ToString("0.00", CultureInfo.InvariantCulture)} {r.Moneda}";
            Console.WriteLine($"{Truncar(r.Tienda, 18),-18} {precio,10} {Truncar(r.Marca ?? "-", 14),-14} {Truncar(r.Categoria ?? "-", 16),-16} {Truncar(r.Titulo, 52)}");
        }
    }

    private static string Truncar(string texto, int longitud) =>
        texto.Length <= longitud ? texto : texto[..longitud];
}
