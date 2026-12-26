# secrets 1.0.0

Aléatoire cryptographique fourni par le système d'exploitation via `systcm` (Linux getrandom, Windows BCryptGenRandom). Lumino **2.6.2** natif, sans DLL propre au package.

```powershell
lpm install secrets
```

```lumino
addm //secrets, Console//
#[secrets, Console]#.init()
var token:(string)=secrets.tokenHex(32)
var number:(int)=secrets.secureInt(0,100)
Console.println(number)
```

| Fonction | Résultat |
|---|---|
| `secureBytes(n=32)` / `token_bytes(n=32)` | n octets aléatoires (bytes) |
| `tokenHex(n=32)` / `token_hex(n=32)` | 2n caractères hexadécimaux (string) |
| `secureInt(low, high)` | Entier uniforme, deux bornes incluses |
| `randbelow(n)` | Entier uniforme 0 ≤ résultat < n |
| `choice(values)` | Élément choisi uniformément dans une liste, tuple, chaîne ou bytes non vide |

Les demandes d'octets sont limitées à 1 MiB ; `secureInt` accepte les bornes signées 64 bits, `randbelow` accepte 1 à 2^63. Les entrées invalides lèvent une erreur. La qualité de l'aléatoire dépend du CSPRNG de l'OS, non d'un générateur pseudo-aléatoire Lumino. Ne pas journaliser ou afficher les secrets destinés à l'authentification.
