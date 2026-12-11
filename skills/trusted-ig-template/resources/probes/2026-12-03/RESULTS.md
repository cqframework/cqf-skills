# Probe, 2026-12-03

One small, self-contained run of the Ant behaviour that rule 8's "escapes newlines and `\` in the
values" depends on. It continues the numbering of the 2026-11-17 and 2026-11-24 probes. Nothing here
runs the IG Publisher.

- Ant 1.10.18, still the version the IG Publisher's `pom.xml` names at 3.0.9, run as
  `java -cp ant-1.10.18.jar;ant-launcher-1.10.18.jar org.apache.tools.ant.Main` in the folder.
- OpenJDK 21.0.13.1 (Temurin) and its built-in XSLT processor (XSLTC, XSLT 1.0), which Ant's `<xslt>`
  uses unless another processor is on the classpath.

Run it in a copy of this folder; it writes output files.

## 5. A backslash in a value written to a properties file

`5-loadproperties-backslash/`: as in probe 1, a stylesheet writes `igVersion=<the IG's version>` and then
`R4=Y` to a text file, and `<loadproperties>` loads it. The IG's version is `1.0.0\`. Both stylesheets
apply `normalize-space()`, probe 1's fix for line breaks:

- `versions-nl.xslt` leaves the backslash as it is;
- `versions-escaped.xslt` also doubles every backslash, with a recursive named template (XSLT 1.0 has no
  `replace()`).

```text
[echo] versions-nl: igVersion=[1.0.0R4=Y] R4 set=NO
[echo] versions-escaped: igVersion=[1.0.0\] R4 set=yes
out-versions-nl.txt:
igVersion=1.0.0\
R4=Y
out-versions-escaped.txt:
igVersion=1.0.0\\
R4=Y
```

- In a properties file a `\` at the end of a line continues the value on the next line. So the IG's
  trailing backslash joined the stylesheet's next line, `R4=Y`, onto `igVersion`, and `R4` was never
  set: the IG removed a property the template wrote. Removing line breaks doesn't prevent this.
- With every `\` written as `\\`, the value is read back as the IG wrote it, and `R4` is set.
- A `\` elsewhere in a value is also read as an escape (`\u0041`, `\t`) in Java's properties format (not
  run here), so escape them all, not only a trailing one.
