# Bundle Scope

[Open the report viewer](https://pickle233333.github.io/bundle-scope/) · [Example report](demo.json)

Which files made the new build larger? Compare two IPA, APK or ZIP archives locally, then set a byte budget in CI. The CLI uses the Python standard library. The viewer reads its input in your browser.

### Try a small release

```sh
python3 example.py
python3 -m unittest -v
```

The synthetic release adds a 32 KiB voice clip, grows a lesson database, shrinks an image and drops a font. The package grows by 36,940 bytes. The difference between the sum of those file changes and the final result is ZIP overhead.

### Check a real build

```sh
python3 bundle_scope.py old.ipa new.ipa --top 12
python3 bundle_scope.py old.apk new.apk --max-growth 524288 --max-size 104857600 --json > report.json
```

Open `index.html` locally and choose the JSON file. The viewer accepts reports up to 16 MiB. File paths can identify private features, so review reports before sharing them.

| Exit | Meaning |
| --- | --- |
| 0 | Both specified limits are met |
| 1 | Growth or final size exceeds a limit. JSON still contains the report |
| 2 | Invalid arguments, unreadable archive or ambiguous duplicate paths |

### What the numbers mean

The reader compares each path’s packed size, raw size and CRC from ZIP metadata without extracting any files. Matching raw size and CRC with a different compressed size is marked `repacked`. These are hints, not a content verification mechanism. Renames count as removal and addition. Categories come from extensions. The container row accounts for headers, directory records, signing blocks and any other bytes outside file payloads.

The measurement is the archive on disk. App thinning, installed size and store download estimates are outside its scope. Use trusted build outputs. Reading a very large central directory consumes memory proportional to the number of entries.
