# Diagnostics 0.4.1 Beta

Format commun: `[L041/ETAPE/CATEGORIE] fichier:ligne:colonne: message`.

| Etape | Signification |
|---|---|
| COMPILATION/INPUT | Fichier absent ou mauvaise entrée |
| COMPILATION/LEXER | Commentaire ou chaîne non terminés, échappement invalide |
| COMPILATION/PARSER | Syntaxe invalide, jeton attendu |
| COMPILATION/TYPES | Type déclaré non supporté |
| COMPILATION/SYMBOLS | Nom ou fonction inconnus, doublons, arité |
| COMPILATION/CONTROL | Return hors fonction ou cible de boucle invalide |
| COMPILATION/LLINK | Module absent, cycle, alias, initialisation |
| INTERNAL/LIR-VERIFY | Pile incohérente, branchement hors fonction |
| EXECUTION/TYPE | Type réel incompatible |
| EXECUTION/CONST | Réaffectation d'une constante |
| EXECUTION/ARITHMETIC | Division par zéro, décalage invalide |
| EXECUTION/BIGINT | Opérateur multiprécision non implémenté |
| EXECUTION/INDEX | Indice hors limites, clé inconnue, tuple immuable |
| EXECUTION/CALL, RETURN | Arity/type de retour ou absence de retour |
| EXECUTION/NATIVE | Intrinsèque, ABI ou argument natif invalide |
| EXECUTION/IO, ASSERT | Erreurs d'E/S et assertions |
| INTERNAL/AOT, STACK, LIR | Erreur interne |
| BUILD/* | Etape du script de reconstruction |

Exemple vérifié en mode interprété et AOT :

```text
[L041/EXECUTION/ARITHMETIC] tests/trace_error.lmno:4:13: division by zero
Call stack:
  at inner called from tests/trace_error.lmno:6:38
  at outer called from tests/trace_error.lmno:7:15
```

Les diagnostics gérés par le nouveau moteur retournent le statut 2; succès 0. `exit(n)` retourne le code explicitement demandé. Les erreurs peuvent être écrites sur stdout dans cette beta. `--check` ne réalise pas toutes les vérifications de types statiques; `--dump-lir` affiche les opcodes, opérandes et provenance. `compile_program.ps1` retient la source abaissée sur échec du backend. L'ancien backend peut retourner les codes LC/LR de la 0.4.0. Les fautes matérielles et les DLL tierces peuvent arrêter le processus sans diagnostic du moteur; les messages bas niveau du bootstrap peuvent désigner le runtime généré et non la ligne source utilisateur. Les chemins ANSI/ASCII restent la cible actuelle.
