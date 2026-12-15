"""Tests for audit_template.py: a clean template passes, and each broken rule is reported."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_template as A  # noqa: E402

ANT = """<project name="template" default="onGenerate">
  <import file="${ig.scripts}/common.xml"/>
  <property name="dir.includes" value="${ig.temp}/_includes"/>
  <macrodef name="fetch">
    <attribute name="file"/>
    <sequential>
      <get src="https://hl7.org/fhir/R4/@{file}" dest="${ig.template}/schemas" ignoreerrors="true"/>
    </sequential>
  </macrodef>
  <target name="schemas" unless="${ig.networkprohibited}">
    <fetch file="fhir-single.xsd"/>
  </target>
  <target name="versions">
    <xslt in="${onGenerate.ig.source}xml" out="${ig.template}/versions.txt" style="${ig.scripts}/versions.xslt"/>
    <loadproperties srcfile="${ig.template}/versions.txt"/>
    <loadfile property="groupings" srcFile="${ig.scripts}/groupings.txt"/>
  </target>
  <target name="diagrams">
    <java jar="${ig.scripts}/tool.jar" fork="true">
      <arg line="-o ${dir.includes}"/>
    </java>
  </target>
  <target name="onGenerate" depends="schemas,versions,diagrams"/>
  <scriptdef name="append" language="javascript">
    <attribute name="files"/>
    self.project.setProperty("onGenerate.files", self.project.getProperty("onGenerate.files").concat(";").concat(attributes.get("files")));
  </scriptdef>
</project>
"""
COMMON = '<project name="common"><target name="noop"/></project>\n'
VERSIONS = r"""<xsl:stylesheet version="1.0" xmlns:f="http://hl7.org/fhir" xmlns:xsl="http://www.w3.org/1999/XSL/Transform">
  <xsl:output method="text"/>
  <xsl:template match="f:ImplementationGuide">
    <xsl:text>igVersion=</xsl:text>
    <xsl:call-template name="prop-escape">
      <xsl:with-param name="s" select="normalize-space(f:version/@value)"/>
    </xsl:call-template>
    <xsl:text>&#xa;</xsl:text>
  </xsl:template>
  <xsl:template name="prop-escape">
    <xsl:param name="s"/>
    <xsl:choose>
      <xsl:when test="contains($s, '\')">
        <xsl:value-of select="concat(substring-before($s, '\'), '\\')"/>
        <xsl:call-template name="prop-escape">
          <xsl:with-param name="s" select="substring-after($s, '\')"/>
        </xsl:call-template>
      </xsl:when>
      <xsl:otherwise><xsl:value-of select="$s"/></xsl:otherwise>
    </xsl:choose>
  </xsl:template>
</xsl:stylesheet>
"""
PAGES = """<xsl:stylesheet version="1.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform">
  <xsl:template match="@*|node()"><xsl:copy><xsl:apply-templates select="@*|node()"/></xsl:copy></xsl:template>
</xsl:stylesheet>
"""
PAGEBEGIN = """<html>
  <head>{% comment %}The content security policy, first (rule 18){% endcomment %}{% if site.data.fhir.csp %}<meta http-equiv="Content-Security-Policy" content="{{site.data.fhir.csp | escape}}"/>{% endif %}
    <title>{{ site.data.fhir.ig.title | escape }}</title>
    <script type="text/javascript" src="fhir-table-scripts.js"> </script>
    <script type="text/javascript" src="fhir-publisher-scripts.js"> </script>
    <script type="text/javascript" src="assets/js/tabs.js"> </script>
    <script type="application/json" id="info">{"a": 1}</script>
  </head>
  <body><a href="#" data-fhir-action="toggle" data-fhir-target="{{ page.id | escape }}">x</a>
"""
CONFIG = {
    "script": "scripts/ant.xml",
    "otherScripts": ["scripts/common.xml"],
    "targets": {"onGenerate": "onGenerate"},
    "pre-process": [{"folder": "input/pages", "relativePath": "_includes",
                     "transform": "template/scripts/pages.xslt"}],
}


def template(tmp_path: Path, **override) -> Path:
    files = {
        "config.json": json.dumps(CONFIG),
        "scripts/ant.xml": ANT,
        "scripts/common.xml": COMMON,
        "scripts/versions.xslt": VERSIONS,
        "scripts/pages.xslt": PAGES,
        "scripts/groupings.txt": "a=b\n",
        "content/assets/css/site.css": "body {}\n",
        "includes/header.html": "<div/>\n",
        "includes/fragment-pagebegin.html": PAGEBEGIN,
        "content/assets/js/tabs.js": "document.querySelectorAll('[data-fhir-action]').forEach(function (e) {});\n",
    }
    files.update(override)
    root = tmp_path / "t"
    for rel, text in files.items():
        if text is None:
            continue
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    return root


def codes(root: Path, level="ERROR") -> set[str]:
    return {f.code for f in A.audit(root) if f.level == level}


def test_clean_template(tmp_path):
    findings = A.audit(template(tmp_path))
    assert [str(f) for f in findings if f.level == "ERROR"] == []


def test_missing_other_scripts(tmp_path):
    cfg = dict(CONFIG)
    del cfg["otherScripts"]
    assert {"A01", "A02"} <= codes(template(tmp_path, **{"config.json": json.dumps(cfg)}))


def test_unregistered_ant_file(tmp_path):
    assert codes(template(tmp_path, **{"scripts/extra.xml": COMMON})) == {"A02"}


def test_ant_file_outside_scripts(tmp_path):
    cfg = dict(CONFIG, otherScripts=["scripts/common.xml", "includes/more.xml"])
    root = template(tmp_path, **{"config.json": json.dumps(cfg), "includes/more.xml": COMMON})
    assert codes(root) == {"A02"}


def test_stylesheet_named_xml(tmp_path):
    ant = ANT.replace("${ig.scripts}/versions.xslt", "${ig.scripts}/versions.xml")
    root = template(tmp_path, **{"scripts/ant.xml": ant, "scripts/versions.xml": VERSIONS})
    assert "A03" in codes(root)


def test_relative_style(tmp_path):
    ant = ANT.replace('style="${ig.scripts}/versions.xslt"', 'style="scripts/versions.xslt"')
    assert "A04" in codes(template(tmp_path, **{"scripts/ant.xml": ant}))


def test_mistyped_property(tmp_path):
    ant = ANT.replace('style="${ig.scripts}/versions.xslt"', 'style="{$ig.scripts}/versions.xslt"')
    assert "A04" in codes(template(tmp_path, **{"scripts/ant.xml": ant}))


def test_data_file_outside_scripts(tmp_path):
    ant = ANT.replace('<loadfile property="groupings" srcFile="${ig.scripts}/groupings.txt"/>',
                      '<loadproperties srcfile="${ig.template}/data/settings.txt"/>')
    root = template(tmp_path, **{"scripts/ant.xml": ant})
    assert any(f.code == "A06" and f.level == "WARN" for f in A.audit(root))


def test_import_from_includes(tmp_path):
    ant = ANT.replace('file="${ig.scripts}/common.xml"', 'file="${ig.template}/includes/common.xml"')
    assert "A04" in codes(template(tmp_path, **{"scripts/ant.xml": ant}))


def test_argument_from_unknown_property(tmp_path):
    ant = ANT.replace('-o ${dir.includes}', '-o ${dir.includes} ${igVersion}')
    assert codes(template(tmp_path, **{"scripts/ant.xml": ant})) == {"A05"}


def test_properties_from_raw_ig_value(tmp_path):
    raw = VERSIONS.replace("normalize-space(f:version/@value)", "f:version/@value")
    assert codes(template(tmp_path, **{"scripts/versions.xslt": raw})) == {"A06"}


def test_properties_backslash_not_doubled(tmp_path):
    no_escape = VERSIONS.replace("'\\\\'", "'/'")
    assert no_escape != VERSIONS
    root = template(tmp_path, **{"scripts/versions.xslt": no_escape})
    assert "A06" not in codes(root)
    assert any(f.code == "A06" and "backslash" in f.message for f in A.audit(root) if f.level == "WARN")


def test_properties_escaped_is_clean(tmp_path):
    assert "A06" not in {f.code for f in A.audit(template(tmp_path))}


def test_reads_document():
    assert A.reads_document("normalize-space(f:version/@value)")
    assert A.reads_document("@value")
    assert not A.reads_document("$s")
    assert not A.reads_document("concat(substring-before($s, '\\'), '\\\\')")
    assert not A.reads_document("string-length($s) - 1")


def test_inline_eval(tmp_path):
    ant = ANT.replace('self.project.setProperty(', 'eval(self.project.getProperty("x")); self.project.setProperty(')
    assert codes(template(tmp_path, **{"scripts/ant.xml": ant})) == {"A07"}


def test_preprocess_transform_outside_scripts(tmp_path):
    cfg = json.loads(json.dumps(CONFIG))
    cfg["pre-process"][0]["transform"] = "template/includes/pages.xslt"
    assert "A08" in codes(template(tmp_path, **{"config.json": json.dumps(cfg)}))


def test_preprocess_transform_with_include(tmp_path):
    pages = PAGES.replace('<xsl:template', '<xsl:include href="versions.xslt"/><xsl:template', 1)
    assert codes(template(tmp_path, **{"scripts/pages.xslt": pages})) == {"A08"}


def test_jekyll_plugin(tmp_path):
    root = template(tmp_path, **{"content/_plugins/x.rb": "puts 1\n", "Gemfile": "gem 'x'\n"})
    assert codes(root) == {"A09"}


def test_jekyll_config_ignored(tmp_path):
    # from 3.0.10 a template's _config.yml is ignored: a warning to remove it (rule 13)
    root = template(tmp_path, **{"content/_config.yml": "title: x\n"})
    assert codes(root) == set() and "A09" in warn_codes(root)


def test_server_side_file(tmp_path):
    root = template(tmp_path, **{"content/x.php.txt": "<?php ?>\n", "content/.htaccess": "x\n"})
    assert codes(root) == {"A09"} and sum(f.code == "A09" for f in A.audit(root)) == 2


def test_jekyll_config_plugins(tmp_path):
    root = template(tmp_path, **{"content/_config.yml": "title: x\nplugins:\n  - jekyll-x\n"})
    assert codes(root) == {"A09"}


def test_get_not_gated(tmp_path):
    ant = ANT.replace('<target name="schemas" unless="${ig.networkprohibited}">', '<target name="schemas">')
    assert codes(template(tmp_path, **{"scripts/ant.xml": ant})) == {"A10"}


def test_get_gated_by_name(tmp_path):
    ant = ANT.replace('unless="${ig.networkprohibited}"', 'unless="ig.networkprohibited"')
    assert codes(template(tmp_path, **{"scripts/ant.xml": ant})) == {"A10"}


def test_get_url_from_property(tmp_path):
    ant = ANT.replace("https://hl7.org/fhir/R4/@{file}", "${igCanonical}/@{file}")
    assert codes(template(tmp_path, **{"scripts/ant.xml": ant})) == {"A10"}


def test_get_rule_11_download(tmp_path):
    ant = ANT.replace("https://hl7.org/fhir/R4/@{file}",
                      "https://github.com/HL7/JIRA-Spec-Artifacts/raw/master/xml/${jira.name}.xml")
    root = template(tmp_path, **{"scripts/ant.xml": ant})
    assert "A10" not in codes(root)
    warns = [f for f in A.audit(root) if f.code == "A10" and f.level == "WARN"]
    assert len(warns) == 1 and warns[0].rule == "11" and "ignoreerrors" not in warns[0].message


def test_get_rule_11_download_not_optional(tmp_path):
    ant = ANT.replace("https://hl7.org/fhir/R4/@{file}",
                      "https://github.com/HL7/JIRA-Spec-Artifacts/raw/master/xml/${jira.name}.xml")
    ant = ant.replace(' ignoreerrors="true"', "")
    warns = [f for f in A.audit(template(tmp_path, **{"scripts/ant.xml": ant})) if f.code == "A10"]
    assert [f.level for f in warns] == ["WARN"] and "ignoreerrors" in warns[0].message


def test_get_host_from_property(tmp_path):
    ant = ANT.replace("https://hl7.org/fhir/R4/@{file}", "https://${host}/fhir/@{file}")
    assert codes(template(tmp_path, **{"scripts/ant.xml": ant})) == {"A10"}


def test_extension_namespace(tmp_path):
    ext = VERSIONS.replace('xmlns:f=', 'xmlns:j="http://xml.apache.org/xalan/java" xmlns:f=')
    assert codes(template(tmp_path, **{"scripts/versions.xslt": ext})) == {"A11"}


def test_result_document(tmp_path):
    rd = PAGES.replace("<xsl:copy>", '<xsl:result-document href="x"/><xsl:copy>')
    assert "A11" in codes(template(tmp_path, **{"scripts/pages.xslt": rd}))


def test_main_exit_status(tmp_path, capsys):
    assert A.main([str(template(tmp_path))]) == 0
    assert A.main([str(template(tmp_path / "b", **{"Gemfile": "x"}))]) == 1


def warn_codes(root: Path) -> set[str]:
    return codes(root, level="WARN")


def test_path_from_ig_value(tmp_path):
    ant = ANT.replace('<target name="diagrams">',
                      '<target name="langs"><copy todir="${ig.temp}/_includes/${lang}"><fileset dir="${ig.template}/includes"/></copy></target>\n'
                      '  <target name="diagrams">')
    assert codes(template(tmp_path, **{"scripts/ant.xml": ant})) == {"A12"}


def test_publisher_target_properties_are_fixed(tmp_path):
    # <target>.ig.source and .ig.dest come from the publisher, so a path built from them is fine
    assert "A12" not in codes(template(tmp_path))


def test_echo_of_ig_value(tmp_path):
    ant = ANT.replace('<target name="diagrams">',
                      '<target name="stamp"><echo file="${ig.temp}/_includes/stamp.html" message="${igVersion}"/></target>\n'
                      '  <target name="diagrams">')
    root = template(tmp_path, **{"scripts/ant.xml": ant})
    assert "A12" in warn_codes(root) and "A12" not in codes(root)


def test_liquid_dynamic_include(tmp_path):
    # allowed from publisher or template values (rule 14), so a warning to check where the value comes from
    root = template(tmp_path, **{"includes/menu.html": "{% include {{ page.menu }} %}\n"})
    assert codes(root) == set() and "A13" in warn_codes(root)


def test_liquid_value_in_script(tmp_path):
    # an inline script is refused whatever is in it (rule 15)
    root = template(tmp_path, **{"layouts/default.html": "<script>var t = {{ site.data.ig.title | jsonify }};</script>\n"})
    assert codes(root) == {"A14"}


def test_liquid_value_in_data_block(tmp_path):
    # a data block doesn't run, but a value can still end it (rule 14)
    html = '<script type="application/json">{"t": {{ site.data.ig.title | jsonify }}}</script>\n'
    assert codes(template(tmp_path, **{"layouts/default.html": html})) == {"A13"}


def test_liquid_unescaped_value(tmp_path):
    root = template(tmp_path, **{"layouts/default.html": "<h1>{{ site.data.ig.title }}</h1>\n<p>{{ page.x }}</p>\n"})
    findings = [f for f in A.audit(root) if f.code == "A13"]
    assert [f.level for f in findings] == ["WARN"] and "2 value(s)" in findings[0].message


def test_liquid_escaped_and_commented(tmp_path):
    html = ('<h1>{{ site.data.ig.title | escape }}</h1>\n<a href="{{ page.id | url_encode }}.html">x</a>\n'
            '{{ content }} <!-- publisher HTML -->\n')
    assert "A13" not in codes(template(tmp_path, **{"layouts/default.html": html})) | warn_codes(
        template(tmp_path / "b", **{"layouts/default.html": html}))


def test_liquid_publisher_placeholders_and_include_parameters(tmp_path):
    html = ("{% include fragment-intro.html type='{{[type]}}' id='{{[id]}}' %}\n"
            "{% include {{[id]}}-summary.xhtml %}\n")
    assert "A13" not in codes(template(tmp_path, **{"layouts/layout-profile.html": html}))


# ---- the pages' scripts (rules 15 to 21)

def test_clean_pages_have_no_page_findings(tmp_path):
    findings = A.audit(template(tmp_path))
    assert [str(f) for f in findings if f.code in ("A14", "A15", "A16", "A17")] == []


def test_inline_script(tmp_path):
    findings = [f for f in A.audit(template(tmp_path, **{"includes/x.html": "<script>init();</script>\n"}))
                if f.level == "ERROR"]
    assert [(f.code, f.rule) for f in findings] == [("A14", "15")]


def test_script_sources(tmp_path):
    html = ('<script src="https://example.org/x.js"></script>\n'
            '<script src="https://www.googletagmanager.com/gtm.js?id=GTM-ABC"></script>\n'
            '<script src="/assets/js/x.js"></script>\n'
            '<script src="assets/js/%2e%2e/x.js"></script>\n'
            '<script src="JaVa\tScript:alert(1)"></script>\n'
            '<script src="https://www.googletagmanager.com/gtag/js?id=G-ABC123"></script>\n'
            '<script src="https://hl7.org/fhir/history-cm.js"></script>\n'
            '<script src="{{site.data.info.assets | escape}}assets/js/x.js"></script>\n')
    findings = [f for f in A.audit(template(tmp_path, **{"includes/x.html": html})) if f.code == "A14"]
    assert [(f.level, f.rule, f.where) for f in findings] == [("ERROR", "16", f"includes/x.html:{n}") for n in range(1, 6)]


def test_analytics_id_from_a_value(tmp_path):
    html = '<script src="https://www.googletagmanager.com/gtag/js?id={{ site.data.ga | url_encode }}"></script>\n'
    root = template(tmp_path, **{"includes/x.html": html})
    assert "A14" not in codes(root) and "A14" in warn_codes(root)


def test_publisher_scripts_missing(tmp_path):
    page = PAGEBEGIN.replace('    <script type="text/javascript" src="fhir-publisher-scripts.js"> </script>\n', "")
    findings = [f for f in A.audit(template(tmp_path, **{"includes/fragment-pagebegin.html": page})) if f.code == "A14"]
    assert [(f.level, f.rule) for f in findings] == [("ERROR", "17"), ("WARN", "17")]


def test_event_handler(tmp_path):
    html = '<a href="#" onClick="toggle()">x</a>\n<button ONLOAD=x>y</button>\n'
    findings = [f for f in A.audit(template(tmp_path, **{"includes/x.html": html})) if f.level == "ERROR"]
    assert [(f.code, f.rule) for f in findings] == [("A15", "18"), ("A15", "18")]


def test_csp_not_first(tmp_path):
    page = PAGEBEGIN.replace("{% if site.data.fhir.csp %}", '<meta charset="utf-8"/>{% if site.data.fhir.csp %}')
    assert codes(template(tmp_path, **{"includes/fragment-pagebegin.html": page})) == {"A15"}


def test_csp_missing_from_a_page_with_its_own_head(tmp_path):
    html = "<html><head><title>Search</title></head><body/></html>\n"
    findings = [f for f in A.audit(template(tmp_path, **{"content/searchform.html": html})) if f.level == "ERROR"]
    assert [(f.code, f.where) for f in findings] == [("A15", "content/searchform.html:1")]


def test_urls_that_run_script(tmp_path):
    html = ('<a href=" JAVA&#9;script:x">a</a>\n<a href="vbscript:x">b</a>\n<base href="https://example.org/"/>\n'
            '<iframe srcdoc="x"></iframe>\n<iframe src="data:text/html,x"></iframe>\n'
            '<meta http-equiv="refresh" content="0; url=javascript:x"/>\n<a href="https://example.org/">ok</a>\n')
    findings = [f for f in A.audit(template(tmp_path, **{"includes/x.html": html})) if f.code == "A16"]
    assert [f.where for f in findings] == [f"includes/x.html:{n}" for n in (1, 2, 3, 4, 5, 6)]


def test_files_that_are_not_pages(tmp_path):
    root = template(tmp_path, **{"content/a.xml": '<?xml version="1.0"?>\n<?xml-stylesheet href="x.xsl"?>\n<a/>\n',
                                 "content/b.svgz": "x", "content/c.dat": "  <html><script>x</script></html>\n",
                                 "content/d.dat": "plain\n"})
    findings = [(f.level, f.where) for f in A.audit(root) if f.code == "A16"]
    assert sorted(findings) == [("ERROR", "content/a.xml"), ("ERROR", "content/b.svgz"), ("WARN", "content/c.dat")]


def test_markdownify_in_js_and_data(tmp_path):
    root = template(tmp_path, **{"content/assets/js/d.js": "---\n---\nvar d = {{ site.data.ig.description | markdownify | jsonify }};\n",
                                 "data/x.yml": "d: '{{ page.description | markdownify }}'\n"})
    findings = [(f.code, f.rule, f.level) for f in A.audit(root) if f.code == "A17"]
    assert sorted(findings) == [("A17", "14", "ERROR"), ("A17", "20", "ERROR")]


def test_front_matter_values_need_jsonify(tmp_path):
    js = "---\n---\nvar a = {{ site.data.ig.title | jsonify }};\nvar b = '{{ site.data.ig.name }}';\n"
    findings = [f for f in A.audit(template(tmp_path, **{"content/assets/js/d.js": js})) if f.code == "A17"]
    assert [(f.level, f.rule, f.where) for f in findings] == [("WARN", "20", "content/assets/js/d.js:4")]


def test_script_inserts_html(tmp_path):
    js = ("cell.innerHTML = row.title;\n$('#x').html(row.d);\ncell.textContent = row.title;\n"
          "x.innerHTML === y;\nvar r = /eval(?:cmd)?/;\nel.insertAdjacentHTML('beforeend', '<a onclick=\"x\">');\n")
    findings = [(f.code, f.rule, f.message.split(' ')[0]) for f in A.audit(template(tmp_path, **{"content/assets/js/t.js": js}))
                if f.code in ("A15", "A17")]
    assert sorted(findings) == [("A15", "18", "1"), ("A17", "21", "3")]
