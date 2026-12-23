# fejuz: YAML lint and format

fejuz checks YAML files for common errors and tidies their whitespace and comments. It has two commands that do separate things: `lint` reports problems, `fmt` fixes layout. It is a single Python 3.10+ script and uses no YAML library.

## Linting

```console
$ python3 yamltidy.py lint sample.yml
```

```text
sample.yml:2: warning: trailing whitespace
sample.yml:7: warning: unquoted 'yes' is a boolean to YAML 1.1 parsers
sample.yml:16: error: duplicate key 'port' (first on line 3)
```

The duplicate key is the one worth a build failure: many loaders accept it and silently keep one of the two values. Also reported are tabs in indentation, lines over `--max-length` (120 unless changed) and a missing final newline. Any finding, warning or error, makes the exit status 1.

## Formatting

By default `fmt` changes nothing and prints a unified diff:

```console
$ python3 yamltidy.py fmt sample.yml
--- sample.yml
+++ sample.yml (formatted)
@@ -1,12 +1,10 @@
-#service config
-name:    web  
+# service config
+name: web
 port: 8080
-
-
 
 debug: yes
 env:
-  - key:   A
+  - key: A
     value: 1
   - key: B
     value: 2
```

That exits 1 when a file would change, which works as a CI check. Add `--write` to save the result.

The edits are: strip trailing spaces, use one space after a key's colon, add a space after `#` in full-line comments, collapse runs of blank lines into one, convert CRLF to LF and end the file with one newline. Indentation and quoting are never altered, and the contents of `|` and `>` block scalars are left exactly as written, odd spacing included.

The formatter does not remove the duplicate key or quote `yes`. Those change meaning, so they are yours to decide.

## The subset of YAML it understands

Because it works line by line, it is not a validator. A file with an unclosed quote or bracket, or nonsense indentation, can pass `lint` without complaint; load it with your application's parser to prove it is valid. Duplicate detection covers block-style mappings, including mappings inside lists and separate `---` documents, but not `{a: 1, a: 2}` flow style. Multi-line quoted or plain strings are not recognised as such, so a continuation line that looks like `key:   value` could be reformatted. Review the diff before using `--write` on files that contain them.

## Using it on a repository

Run `lint` on every changed file in CI, and keep `fmt` for people: preview, then `--write`. Both commands accept several files, as in `python3 yamltidy.py lint *.yml`. A file that cannot be opened or is not UTF-8 stops the run with status 2, so it is never mistaken for a clean result. Running `fmt` on an already formatted file prints nothing and exits 0. Comment lines starting `#!` and banner lines made of repeated `#` characters are not given an extra space. Line numbers in `lint` output are those of the file as it is on disk, so editors can jump straight to them.
