# uuid 1.0.0

Identifiants aléatoires UUID version 4, générés par l'OS via `systcm.uuid4`. Lumino **2.6.2** natif, Windows/Linux, pas de DLL propre au package.

```powershell
lpm install uuid
```

```lumino
addm //uuid, Console//
#[uuid, Console]#.init()
var id:(string)=uuid.uuid4()
assert(uuid.isV4(id))
Console.println(id)
```

- `uuid4()` : chaîne de 36 caractères, représentation canonique minuscule avec tirets, bits de version 4 et variant RFC.
- `isValid(value)` : TRUE si la chaîne possède une représentation UUID hexadécimale canonique avec les tirets aux bonnes positions, sans restriction de version/variant.
- `isV4(value)` : format canonique valide, version 4, variant RFC (8/9/a/b).

Les vérifications acceptent les lettres hexadécimales majuscules ou minuscules. Les UUID aléatoires offrent une très faible probabilité de collision, pas une garantie d'unicité universelle. Ce package ne crée pas les versions temporelles ou de namespace.
