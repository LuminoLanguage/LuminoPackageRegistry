# filelock 1.0.0

Verrous de fichiers interprocessus **coopératifs et exclusifs** via `systcm.lockFile`. Lumino **2.6.2** natif, Windows/Linux, aucune DLL propre au package.

```powershell
lpm install filelock
```

```lumino
addm //filelock, Console//
#[filelock, Console]#.init()
var handle:(any)=filelock.acquire("data.lock",500)
if(handle==VOID):{
    Console.println("Occupé")
}else():{
    try:{
        Console.println("Accès protégé")
    }finally:{
        filelock.release(handle)
    }
}
```

- `acquire(path, timeout_ms=0)` : handle opaque, ou VOID si le fichier est déjà verrouillé après le délai. Zéro signifie essai immédiat.
- `release(handle)` : libère le handle détenu ; erreur si handle invalide.
- `lockCount()` : nombre de verrous détenus par le module.
- `withLock(path, callback, timeout_ms=0)` : exécute un callback sans argument sous verrou, renvoie son résultat, libère le verrou même si le callback lève une exception. Lève une erreur sur contention après timeout.
- `Lock(path)` : objet explicite avec `acquire(timeout_ms=0)` et `release()` renvoyant TRUE en cas de succès, `held()` pour l'état. Un deuxième acquire quand déjà détenu est une erreur. Ne pas modifier directement ses attributs. Ce n'est pas un gestionnaire à destruction automatique.

```lumino
addm //filelock, Console//
#[filelock, Console]#.init()
function updateData(;return:(int)):{
    ^ écrire les données protégées ici ^
    return 42
}
Console.println(filelock.withLock("data.lock",updateData,500))
```

La limite native est de 64 verrous simultanément. Le fichier du verrou est **volontairement conservé après release** ; ne pas le supprimer pour éviter que deux processus verrouillent des objets différents. Le verrou est consultatif : tous les participants doivent coopérer et employer le même chemin. Ce n'est pas un remplacement des permissions de fichiers. Un verrou n'est pas une transaction de base de données.
