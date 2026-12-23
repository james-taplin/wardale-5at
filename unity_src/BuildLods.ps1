param([string]$OutputName = 'test9_textures')
# LODs must use the textured derivative. Route the old entry point through the current full pipeline.
& (Join-Path $PSScriptRoot 'BuildTextures.ps1') -OutputName $OutputName
