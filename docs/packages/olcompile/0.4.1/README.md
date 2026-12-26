# Lumino 0.4.1 Beta — réécriture LIR/LVS

**Windows x64, préversion expérimentale.** Nouvelle architecture écrite en Lumino. Les deux exécutables sont natifs. Le compilateur possède un frontend AOT nouveau, mais utilise encore le générateur x64/PE historique en dernière phase d'amorçage. Ce n'est pas encore un compilateur entièrement auto-hébergé ni un remplacement complet de CLumino.

## Utiliser le moteur

Extraire tout le ZIP. Dans PowerShell, depuis le dossier extrait :

```powershell
.\lumino.exe --version
.\lumino.exe tests\mixed_native.lmno
.\lumino.exe tests\bigint.lmno
.\lumino.exe tests\trace_error.lmno
.\olcompile.exe --check tests\math.lmno
.\olcompile.exe --dump-lir tests\math.lmno
.\olcompile.bat tests\mixed_native.lmno main.exe
.\main.exe
```

La compilation refuse d'écraser un EXE existant. `olcompile.bat` et `compile_program.bat` réalisent toutes les étapes de compilation et peuvent aussi demander les deux chemins si lancés sans arguments. `olcompile.exe --lower FILE.lmno` seul produit une source de bas niveau sur stdout (pas un EXE). Les EXE produits ne contiennent ni VM de LIR, ni texte du programme d'origine à réinterpréter : ils contiennent des blocs natifs, des appels de fonctions natifs et le runtime LVS commun. Les blocs sont reliés par une sélection de bloc `pc`; c'est une AOT préliminaire, pas encore une génération de branche machine directe pour chaque saut LIR. Les appels dynamiques aux fonctions de DLL restent des dépendances externes.

`compile.bat` reconstruit les deux moteurs, en assemblant les fichiers `src/`, vérifiant le package d'amorçage, compilant deux candidats, exécutant les tests Windows et sauvegardant les anciens EXE avant leur remplacement. Les logs sont écrits dans `logs/`. En cas d'échec avant promotion, les candidats restent inspectables. `test.bat` exécute les tests d'interprétation et un choix de tests AOT. `test.bat -Full` exécute toutes les variantes. Python n'est pas requis pour utiliser ou recompiler sur Windows.

## Architecture

```text
src/
  frontend.lmno     Lexer + Parser + AST + résolution de modules source
  lir.lmno          Résolution lexicale, symboles, AST -> LIR, branchements
  lopt.lmno         Vérification des branches/pile et pliage de constantes
  runtime.lmno      LVS, opérations dynamiques, BigInt, collections, systm
  vm.lmno           Interprétation du LIR
  aot.lmno          Abaissement en blocs natifs
  main.lmno         CLI de l'interpréteur
  compiler-main.lmno CLI du compilateur
  aot-runtime.lmno  Copie générée du runtime commun, utilisée par --lower
lumino.lmno        Source assemblée de l'interpréteur
olcompile.lmno     Source assemblée du frontend AOT
lumino.exe         Moteur natif
olcompile.exe      Frontend AOT natif
bootstrap_backend.lmno  Ancien émetteur x64/PE, distinct du nouveau frontend
.venv/             CLumino et ancien package olcompile 0.4.0, amorçage uniquement
packages/int/systm/systm.lmno  Documentation du module intrinsèque
```

Modifier les composants dans `src/`, puis `compile.bat` régénère les deux sources assemblées. Ne pas modifier directement les sources assemblées si l'on souhaite garder les composants synchronisés. Les deux utilisent les mêmes fichiers de frontend, LIR, LOPT et runtime. Le backend historique reste nécessaire **pendant la compilation**, pas pour exécuter un programme compilé ou utiliser le nouvel interpréteur. Le fichier `bootstrap_backend.lmno` correspond à la source du package historique local, conservée pour la validation Linux. Aucun changement du registre LPM officiel.

## LVS

Chaque valeur utilisateur est représentée par un handle vers un enregistrement de 16 octets :

- offset 0: ID (`byte`), offset 1: flags (`byte`), offsets 2..7: alignement, offset 8: payload 64 bits.
- ID 0 = VOID, 1 = int64, 2 = BigInt (chaîne décimale canonique), 4 = bool, 5 = string, 8 = ptr, 255 = collections génériques. `any` est un type déclaré, pas une valeur scalaire. Un entier peut changer d'ID de 1 à 2 automatiquement.
- flags 0..2 : catégorie (0 scalaire, 1 lst, 2 dct, 3 tuple), bit 3 HEAP, bit 4 PINNED réservé, bit 5 NATIVE, bit 6 CONST, bit 7 TMP. Les flags de binding sont effacés lors de la copie d'une valeur.
- Les collections ont un en-tête stable (longueur, capacité, adresse) et des éléments LVS contigus. Les références partagent le payload; la croissance ne change pas l'adresse de l'en-tête. Les tuples sont immuables. Les dictionnaires acceptent les clés scalaires et utilisent une recherche linéaire. Les clés collections ne sont pas un mécanisme de hachage général.
- Les bindings locaux sont nettoyés à la sortie de leur portée, y compris sur les branchements ciblés et les retours. Pas de LGC général : les valeurs temporaires, chaînes et payloads ne sont pas systématiquement libérés. Ne pas utiliser pour des tâches longues en production.

## Fonctionnalités

Les chemins VM et AOT supportent int64/BigInt (promotion +, -, *, /%, %, comparaisons), bool, string ASCII, any, ptr, listes/dictionnaires/tuples hétérogènes, indexation et mutation des collections mutables, const/tmp, fonctions récursives typées, if/else, while, for et for-in indexé sur séquences, break/continue ciblés, court-circuit AND/OR, modules source statiquement résolus avec alias, fonctions natives scalaires systm. `--check` vérifie la syntaxe, les noms et la cohérence du LIR sans exécuter le programme; les types dynamiques sont contrôlés à l'exécution. LOPT plie certaines additions, soustractions et multiplications de petits entiers littéraux.

Restent non implémentés: float, complex, classes, lambdas, exceptions récupérables, paramètres par défaut, globals, Unicode complet, sets/bytes et types natifs standalone supplémentaires, opérateurs complets (notamment **, /, bitwise BigInt), LGC, LIR public sérialisable, ABI lmpkg-3, compatibilité lmpkg-2, génération native DLL, LPE autonome, auto-compilation. Les modules source n'acceptent pas encore de code d'initialisation arbitraire ou de données globales; cycles et imports sélectifs non supportés. Les modules système standard ne sont pas tous réécrits. Les opérations systm.call restent limitées à huit arguments scalaires sans ABI flottante ou callbacks. Le lecteur de source du moteur natif historique reste limité à 64 Kio par fichier, mais l'assembleur accepte des sources plus longues. Le REPL est composé de fragments indépendants (pas de variables persistantes entre lignes), et une erreur termine la session. Pas de budget d'instructions pour les boucles infinies. Voir [COMPATIBILITY.md](COMPATIBILITY.md).

## Validation

[Sources et tests de la préversion](../../../../preview/olcompile/0.4.1).

Le journal `regression.log` décrit les tests exécutés avec `dev-validation/verify_new.py`. Le banc local compile les sources Lumino par l'adaptateur Python de l'ancien moteur, puis exécute les instructions machine x64 des PE avec un mappeur Linux et des substitutions des API Windows. Les exemples de DLL sont de vraies DLL PE, mais leurs fonctions sont simulées dans ce banc. Les EXE, les scripts PowerShell et la recompilation réelle via CLumino sur Windows ne sont pas validés ici. Ne pas confondre les résultats locaux avec une certification Windows.
