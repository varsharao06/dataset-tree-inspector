# Dataset Tree Inspector

**Individual project · Varsha S Rao**

Check the size and structure of a dataset before loading it. This local Python tool reports file counts, folder counts, logical bytes and file types. ZIP inspection reads the directory metadata without extracting files. The default JSON output omits names and paths.

## Run locally

Use Python 3.12 with the standard library. Pass one local folder or ZIP path.

```sh
python inventory.py /path/to/dataset
python inventory.py /path/to/dataset.zip
python -m unittest -v
```

For a local view of filenames, add the optional tree flag. The following command displays up to eight entries per folder, three levels deep.

```sh
python inventory.py /path/to/dataset.zip --tree --depth 3 --limit 8
```

Add --hidden to show dot-prefixed entries. Keep this preview private. File and directory names can identify individuals. The complete counts include dot entries even when hidden from the preview.

## Verification runs

The source Colab notebook contains code for ZIP extraction, a directory tree and an extension summary. It has no saved measurements. These totals come from running the adapted tool on four existing project archives. They describe software packages, with no patient or training data required.

| Package | Files | Folders | Uncompressed bytes |
|---|---:|---:|---:|
| Project collection | 57 | 9 | 112,948 |
| Decision tree | 10 | 1 | 242,880 |
| LSTM | 11 | 1 | 249,989 |
| Dense SIFT | 7 | 1 | 11,994 |
| **Total** | **85** | **12** | **617,811** |

The project collection contains the most entries. The LSTM package is the largest by uncompressed bytes. Totals count entries across archives, including any repeated content. The published JSON holds grouped counts only. The original archives remain private.

## Changes and limits

The original notebook could remove an existing extraction folder and delete the uploaded ZIP. This adaptation accepts an explicit source and reads it in place. It keeps the original folders-first ordering, size display, depth and entry limits, and extension counts. Tree limits affect only the preview.

The source root is excluded from folder counts. A wrapper folder inside a ZIP counts as one folder. A ZIP without directory records can still have implicit parent folders. Special entries such as symbolic links are skipped and counted separately. Ambiguous ZIP paths, conflicting file and directory names, and duplicate file entries stop the scan.

File types use the final suffix in lowercase. Unrecognized extensions are grouped under other. The tool reads declared ZIP sizes and filesystem metadata. It cannot validate contents, detect duplicate samples, establish patient separation or guarantee anonymity. Memory use grows with the number and depth of entries.

Eleven tests cover folder and archive agreement, private names in the optional preview, source preservation, hidden entries, symlink handling, conflicting paths, summary arithmetic and display limits. The tests build temporary inputs from the included project files.
