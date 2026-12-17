// fily-unreal : transforme un asset Unreal (.uasset + .uexp/.ubulk) en fichier utilisable, comme FModel.
// Usage : fily-unreal <dossier de l'asset> <nom.uasset> <dossier de sortie> [--jeu GAME_UE5_4] [--usmap fichier]
// Dernière ligne sur la sortie : {"type": ..., "fichiers": [...]} ou {"erreur": "..."} (lue par Fily).
using System.Text.Json;
using CUE4Parse.FileProvider;
using CUE4Parse.MappingsProvider.Usmap;
using CUE4Parse.UE4.Assets;
using CUE4Parse.UE4.Assets.Exports;
using CUE4Parse.UE4.Assets.Exports.Animation;
using CUE4Parse.UE4.Assets.Exports.SkeletalMesh;
using CUE4Parse.UE4.Assets.Exports.Sound;
using CUE4Parse.UE4.Assets.Exports.StaticMesh;
using CUE4Parse.UE4.Assets.Exports.Texture;
using CUE4Parse.UE4.Objects.UObject;
using CUE4Parse.UE4.Versions;
using CUE4Parse_Conversion;
using CUE4Parse_Conversion.Options;
using CUE4Parse_Conversion.Sounds;
using Newtonsoft.Json;

static int Fin(object resultat)
{
    Console.WriteLine(System.Text.Json.JsonSerializer.Serialize(resultat));
    return resultat is Dictionary<string, object> d && d.ContainsKey("erreur") ? 1 : 0;
}

static Dictionary<string, object> Erreur(string message) => new() { ["erreur"] = message };

if (args.Length < 3)
    return Fin(Erreur("Usage : fily-unreal <dossier> <nom.uasset> <sortie> [--jeu GAME_UE5_4] [--usmap fichier]"));

var (dossier, nom, sortie) = (new DirectoryInfo(args[0]), args[1], args[2]);
string Option(string cle, string defaut) { var i = Array.IndexOf(args, cle); return i >= 0 && i + 1 < args.Length ? args[i + 1] : defaut; }
if (!Enum.TryParse<EGame>(Option("--jeu", "GAME_UE5_4"), out var jeu))
    return Fin(Erreur("Version d'Unreal inconnue."));
var usmap = Option("--usmap", "");

try
{
    var provider = new DefaultFileProvider(dossier, SearchOption.TopDirectoryOnly, new VersionContainer(jeu), StringComparer.OrdinalIgnoreCase);
    if (usmap != "") provider.MappingsContainer = new FileUsmapTypeMappingsProvider(usmap);
    provider.Initialize();
    provider.Mount();   // conteneurs .pak/.utoc non chiffrés du dossier (aucun pour un asset isolé)

    // un nom avec « / » désigne un asset dans un conteneur, sinon un fichier isolé du dossier
    var isole = !nom.Contains('/');
    var chemin = isole ? $"{dossier.Name}/{nom}" : nom;
    IPackage paquet;
    try { paquet = provider.LoadPackage(chemin); }
    catch (Exception e) { return Fin(Erreur(MessageLecture(e, usmap != ""))); }

    var nomPaquet = Path.GetFileNameWithoutExtension(nom.Split('/')[^1]);
    var cuit = paquet.HasFlags(EPackageFlags.PKG_FilterEditorOnly);
    // un asset cuit est coupé en deux : sans son .uexp, il n'a que l'en-tête
    if (isole && cuit && !File.Exists(Path.Combine(dossier.FullName, nomPaquet + ".uexp")))
        return Fin(Erreur("Il manque le fichier .uexp de cet asset : déposez-le avec le .uasset."));
    List<UObject> objets;
    try { objets = paquet.GetExports().ToList(); }
    catch (Exception e) { return Fin(Erreur(MessageLecture(e, usmap != ""))); }
    // l'objet principal porte le nom du paquet ; sinon le premier qu'on sait exporter
    var principal = objets.FirstOrDefault(o => o.Name.Equals(nomPaquet, StringComparison.OrdinalIgnoreCase) && TypeDe(o) != "donnees")
                    ?? objets.FirstOrDefault(o => TypeDe(o) != "donnees");

    Directory.CreateDirectory(sortie);
    if (principal is null)
    {
        var json = Path.GetFullPath(Path.Combine(sortie, nomPaquet + ".json"));
        File.WriteAllText(json, JsonConvert.SerializeObject(objets, Formatting.Indented));
        return Fin(new Dictionary<string, object> { ["type"] = "donnees", ["fichiers"] = new[] { json } });
    }

    var type = TypeDe(principal);
    if (type == "modele" && !cuit)
        return Fin(Erreur("Modèle 3D de l'éditeur : exportez-le depuis Unreal (Asset Actions, Export) ou déposez la version cuite (Saved/Cooked)."));

    if (principal is USoundWave son)
    {
        son.Decode(true, out var format, out var donnees);
        if (donnees is null) return Fin(Erreur("Son illisible dans cet asset."));
        var fichier = Path.GetFullPath(Path.Combine(sortie, $"{nomPaquet}.{format.ToLowerInvariant()}"));
        File.WriteAllBytes(fichier, donnees);
        return Fin(new Dictionary<string, object> { ["type"] = "son", ["fichiers"] = new[] { fichier } });
    }

    // CUE4Parse compose le chemin de sortie avec ces noms, lus dans l'asset : « ../ » sortirait du dossier
    foreach (var o in objets) o.Name = string.Join('_', o.Name.Split('/', '\\', ':'));
    var options = new ExportOptions(meshFormat: EMeshFormat.Gltf2, textureFormat: ETextureFormat.Png,
                                    exportHdrTexturesAsHdr: false, exportMaterials: false);
    var session = new ExportSession();
    session.Add(principal);
    var resultats = await session.RunAsync(sortie, options);
    var fichiers = resultats.Where(r => r.Success).SelectMany(r => r.DiskFilePaths ?? []).ToArray();
    if (fichiers.Length == 0)
    {
        var cause = resultats.FirstOrDefault(r => r.Error is not null)?.Error;
        return Fin(Erreur(type == "texture" && !cuit
            ? "Texture de l'éditeur sans image lisible : exportez-la depuis Unreal ou déposez la version cuite."
            : $"Export impossible : {cause?.Message ?? "aucun fichier produit"}"));
    }
    return Fin(new Dictionary<string, object> { ["type"] = type, ["fichiers"] = fichiers });
}
catch (Exception e)
{
    return Fin(Erreur($"Asset Unreal illisible : {e.Message}"));
}

static string TypeDe(UObject o) => o switch
{
    UTexture => "texture",
    UStaticMesh or USkeletalMesh => "modele",
    USoundWave => "son",
    UAnimationAsset => "animation",
    _ => "donnees",
};

static string MessageLecture(Exception e, bool aUsmap)
{
    Console.Error.WriteLine(e);   // détail pour le journal ; le message court part sur la sortie
    var m = e.Message;
    if (m.Contains("uexp", StringComparison.OrdinalIgnoreCase))
        return "Il manque le fichier .uexp de cet asset : déposez-le avec le .uasset.";
    if (!aUsmap && (m.Contains("mapping", StringComparison.OrdinalIgnoreCase) || m.Contains("Unversioned", StringComparison.OrdinalIgnoreCase)))
        return "Cet asset a besoin du fichier .usmap du jeu.";
    if (m.Contains("magic", StringComparison.OrdinalIgnoreCase))
        return "Ce fichier n'est pas un asset Unreal.";
    return "Asset Unreal illisible : vérifiez la version d'Unreal choisie.";
}
