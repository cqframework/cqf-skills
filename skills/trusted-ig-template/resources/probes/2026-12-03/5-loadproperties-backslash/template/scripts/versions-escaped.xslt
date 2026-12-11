<?xml version="1.0" encoding="UTF-8"?>
<!-- Line breaks removed and every backslash doubled, as rule 8 asks. -->
<xsl:stylesheet version="1.0" xmlns:f="http://hl7.org/fhir" xmlns:xsl="http://www.w3.org/1999/XSL/Transform">
  <xsl:output method="text" encoding="UTF-8"/>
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
  <xsl:template match="f:ImplementationGuide">
    <xsl:text>igVersion=</xsl:text>
    <xsl:call-template name="prop-escape">
      <xsl:with-param name="s" select="normalize-space(f:version/@value)"/>
    </xsl:call-template>
    <xsl:text>&#xa;</xsl:text>
    <xsl:if test="f:fhirVersion/@value[starts-with(., '4.')]">R4=Y&#xa;</xsl:if>
  </xsl:template>
</xsl:stylesheet>
