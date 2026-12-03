<?xml version="1.0" encoding="UTF-8"?>
<xsl:stylesheet version="1.0" xmlns:f="http://hl7.org/fhir" xmlns:xsl="http://www.w3.org/1999/XSL/Transform">
  <xsl:output method="text" encoding="UTF-8"/>
  <xsl:template match="f:ImplementationGuide">
    <xsl:if test="f:fhirVersion/@value[starts-with(., '4.')]">R4=Y&#xa;</xsl:if>
    <!-- normalize-space: a line break in an IG value can't start a property of its own;
         prop-escape: a \ in an IG value can't escape or join the next line -->
    <xsl:text>igVersion=</xsl:text>
    <xsl:call-template name="prop-escape">
      <xsl:with-param name="s" select="normalize-space(f:version/@value)"/>
    </xsl:call-template>
    <xsl:text>&#xa;igTitle=</xsl:text>
    <xsl:call-template name="prop-escape">
      <xsl:with-param name="s" select="normalize-space(f:title/@value)"/>
    </xsl:call-template>
    <xsl:text>&#xa;</xsl:text>
  </xsl:template>

  <!-- writes every \ as \\, as a properties file needs -->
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
