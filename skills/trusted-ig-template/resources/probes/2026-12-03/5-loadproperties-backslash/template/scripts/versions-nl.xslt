<?xml version="1.0" encoding="UTF-8"?>
<!-- Line breaks removed (the 2026-11-17 fix), backslashes left alone. igVersion is written before R4. -->
<xsl:stylesheet version="1.0" xmlns:f="http://hl7.org/fhir" xmlns:xsl="http://www.w3.org/1999/XSL/Transform">
  <xsl:output method="text" encoding="UTF-8"/>
  <xsl:template match="f:ImplementationGuide">
    <xsl:value-of select="concat('igVersion=', normalize-space(f:version/@value), '&#xa;')"/>
    <xsl:if test="f:fhirVersion/@value[starts-with(., '4.')]">R4=Y&#xa;</xsl:if>
  </xsl:template>
</xsl:stylesheet>
