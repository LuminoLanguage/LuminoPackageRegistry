# Compatibilité et chantiers restants

| Fonction | Interprétation | AOT |
|---|---|---|
| Lexer, AST, LIR, symboles, LOPT communs | Oui | Oui |
| LVS dynamique aligné et flags | Oui | Oui |
| int64 + BigInt (décimal, opérations arithmétiques principales) | Oui | Oui |
| any, lst/dct/tuple hétérogènes | Oui | Oui |
| const, tmp, nettoyage des bindings | Oui | Oui |
| fonctions récursives et plus de 4 arguments Lumino | Oui | Oui |
| modules source et alias | Oui, résolution avant exécution | Oui, intégrés |
| for-in | Séquences indexables | Séquences indexables |
| systm et DLL scalar ABI, jusqu'à 8 arguments | Oui | Oui |
| diagnostics source et chaîne d'appels | Oui | Oui |
| float, complex, classes, lambdas, exceptions | Non | Non |
| LGC général | Non | Non |
| ABI universelle lmpkg-3 et ancienne ABI C++ lmpkg-2 | Non | Non |
| Export DLL par compilateur | Non | Non |
| Backend x64/PE neuf | Sans objet | Non, amorçage historique |
| Self-hosting complet | Non | Non |

Le frontend est neuf. Les fonctions de génération PE et les primitives bas niveau du bootstrap ont été réutilisées intentionnellement. Cette beta privilégie la cohérence des valeurs et du pipeline plutôt que la compatibilité immédiate avec toute la syntaxe CLumino. La 0.4.0 avait notamment un REPL persistant par ligne et un budget d'exécution: ces deux fonctionnalités ne sont pas encore portées. Les programmes standard de l'ancien moteur peuvent nécessiter des adaptations. LPM officiel et ses formats restent inchangés.
