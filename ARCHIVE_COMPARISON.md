# Dataset Tree Inspector · Compare a ZIP with a folder

**Individual project · Varsha S Rao**

## Three files on each side, one size change

The draft ZIP and upload folder for the fetal echo segmentation strip audit both contained three files. The ZIP had one extra outer folder. A strict comparison found no matching relative paths. After removing that one wrapper from the comparison, all three paths matched and **two files had the same size**.

A separate check of the source copies confirmed that the two Python files were unchanged. Replacing the draft credit note with the final team credit made the report **29 bytes shorter**. The metadata comparison can flag the size change but cannot explain the edit on its own.

## Four comparisons on real project files

The same three-file ZIP was compared with three local folders. Aligned runs ignore one outer ZIP folder. The byte difference is the folder total minus the uncompressed ZIP total.

| Comparison | Same path and size | Size changes | ZIP only | Folder only | Byte difference |
|---|---:|---:|---:|---:|---:|
| Upload, strict | 0 | 0 | 3 | 3 | −29 |
| Upload, aligned | 2 | 1 | 0 | 0 | −29 |
| Draft tests, aligned | 3 | 0 | 0 | 1 | +241 |
| Release tests, aligned | 2 | 1 | 0 | 1 | +212 |

The test folders also contained a 241-byte aggregate input already present in the target repository. It was excluded from the upload. No entries were skipped. These measurements describe software packaging, with no scans or patient records involved.

## How to read a result

The command uses the existing inventory functions. It compares case-sensitive relative paths, logical file sizes and directory sets, including empty directories and dot entries. It reads ZIP directory metadata without extracting members. Full paths stay local and the JSON contains counts, a status and a wrapper flag.

By default both roots are compared as given. Use the optional flag only if a single extra ZIP directory is intentional. Multiple roots or skipped archive entries prevent unwrapping. A renamed file appears once on each side. Equal sizes do not establish equal contents. No file contents are compared by the command.

## Run locally

Use Python 3.12 from the repository root. Keep the ZIP outside the comparison folder. Replace the example paths with local inputs.

```sh
python compare_archive.py export.zip folder
python compare_archive.py export.zip folder --unwrap
python -m unittest -q test_inventory test_compare_archive
```

Exit 0 means matching metadata, 1 means a difference and 2 means incomplete inspection or an input error. Eleven new tests use temporary copies of existing repository files. The original private release folders and ZIP are excluded.
