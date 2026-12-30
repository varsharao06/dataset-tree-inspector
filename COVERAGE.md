# Polyp evaluation dataset coverage

**Coverage audit · Team project by Varsha S Rao and collaborators**

A polyp evaluation notebook printed a success message after copying files from only one class. This check makes missing classes visible before anyone starts a binary evaluation.

## What the notebook recorded

| Step | Saved output |
|---|---|
| Negative archive | Download completed |
| Positive archive | HTTP 404 and no downloaded ZIP |
| Positive files copied | 0 |
| Negative files copied | 4,275 |
| Final message | Success! |

The download step logged a missing positive archive. The organizer then created both output directories, walked each source, copied files by extension and printed success without checking the counts. A missing source can yield no entries during the walk. An existing destination directory cannot establish that any files were copied.

The numbers are copy counts from the saved run. No fresh download or scan of the original folders was performed. Existing destination files, duplicate frames, labels and the number of unique patients are unknown. The error does not establish why the archive was unavailable or whether it is available today.

## What the counts allow

With zero positive examples in the recorded copies, there is no denominator for sensitivity. A negative-only evaluation could measure a false-positive rate if the labels and predictions were available. This notebook gives neither verified labels nor prediction counts. No performance measure is reported.

The new checker reports the two counts and exits with status 1 when either class is absent. A missing local path is an input error with status 2. The saved replay uses the historical copy counts, so it returns 1 even though the log also describes a download failure.

## Run locally

Use Python 3.12 and the existing Dataset Tree Inspector repository. No additional dependencies are required. Run the commands separately from the repository root.

~~~sh
python coverage_check.py --recorded
python -m unittest -v
python coverage_check.py --positive /path/to/positive --negative /path/to/negative.zip
~~~

| Exit status | Meaning |
|---|---|
| 0 | Each source contains at least one nonempty candidate |
| 1 | At least one class has zero candidates |
| 2 | Missing, unreadable, overlapping or invalid sources |

For a fresh check, supply two distinct folders or ZIP archives outside version control. Use image-only source trees for the intended classes. An archive containing both classes, masks or plots can give misleading counts. Keep related patients and examinations together when planning splits.

## How the checker works

The command reuses inventory.py to read folder entries or ZIP metadata. It matches the six original suffixes, ignoring case (JPG, JPEG, PNG, BMP, TIF and TIFF). Local counts exclude zero-byte files and report them separately. Files with the same case-insensitive basename in different subfolders count as a collision group within a class. Matching names alone do not prove duplicate content.

The original organizer flattened the folder structure. It could retry the same destination name indefinitely when both the original and its numbered alternative existed. The checker avoids that copy step. It never downloads, extracts, copies, renames or deletes source files. Its output omits filenames and paths.

The checker rejects identical or nested source paths, skips special entries and reports how many it skipped. It cannot detect duplicate content across independent paths, decode images, verify labels, establish patient separation or certify evaluation readiness. A successful check answers only whether both sources contain candidate files.

The eight added tests cover the saved result, status codes, input validation, suffix handling, repeated names, folder and ZIP checks, preservation of inputs and omission of private names. The package contains no images, private paths, access credentials or individual results.
