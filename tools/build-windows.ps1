# Package the current dist directory, including all local media and catalogue data.
# Run on Windows with the .NET Framework included in Windows 10 or 11.
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.Drawing

$repo = Split-Path -Parent $PSScriptRoot
$dist = Join-Path $repo 'dist'
$outputDir = Join-Path $repo 'windows'
$framework = Join-Path $env:WINDIR 'Microsoft.NET\Framework\v4.0.30319'
$compiler = Join-Path $framework 'csc.exe'
if (-not (Test-Path -LiteralPath $compiler)) { throw "The .NET Framework compiler is missing at $compiler" }
if (-not (Test-Path -LiteralPath (Join-Path $dist 'index.html'))) { throw 'Build the website in dist first.' }

$buildDir = Join-Path ([IO.Path]::GetTempPath()) ('KUMP-build-' + [guid]::NewGuid().ToString('N'))
[void][IO.Directory]::CreateDirectory($buildDir)
try {
    $archivePath = Join-Path $buildDir 'KumpSite.zip'
    $archiveStream = [IO.File]::OpenWrite($archivePath)
    $archive = [IO.Compression.ZipArchive]::new($archiveStream, [IO.Compression.ZipArchiveMode]::Create)
    try {
        $fontPath = Join-Path $dist 'assets/fonts/Inter.woff2'
        $fontUri = 'data:font/woff2;base64,' + [Convert]::ToBase64String([IO.File]::ReadAllBytes($fontPath))
        $epoch = [DateTimeOffset]::new(2000, 1, 1, 0, 0, 0, [TimeSpan]::Zero)
        $files = [IO.Directory]::GetFiles($dist, '*', [IO.SearchOption]::AllDirectories)
        [Array]::Sort($files, [StringComparer]::Ordinal)
        foreach ($file in $files) {
            $name = $file.Substring($dist.Length + 1).Replace('\', '/')
            $entry = $archive.CreateEntry($name, [IO.Compression.CompressionLevel]::NoCompression)
            $entry.LastWriteTime = $epoch
            $writer = $entry.Open()
            try {
                if ([IO.Path]::GetExtension($name) -in '.html', '.css', '.js', '.json', '.txt') {
                    $text = [IO.File]::ReadAllText($file).Replace("`r`n", "`n")
                    if ($name.EndsWith('.html')) {
                        $text = $text -replace '<link\b(?=[^>]*\brel="preload")(?=[^>]*\bas="font")[^>]*>\n?', ''
                    }
                    if ($name -eq 'assets/ui/site.css') {
                        $text = $text.Replace('../fonts/Inter.woff2', $fontUri)
                    }
                    if ($name -eq '404.html') {
                        # GitHub uses root-relative links on 404 pages, even under a project mount.
                        $mount = [regex]::Match($text, 'href="(?<mount>/[^"]*?)assets/ui/kump\.png"')
                        if (-not $mount.Success) { throw 'Unrecognized 404 page asset URL.' }
                        $prefix = [regex]::Escape($mount.Groups['mount'].Value)
                        $text = $text -replace ("(href|src)=`"" + $prefix + '(?!/)'), '$1="./'
                    }
                    $bytes = [Text.Encoding]::UTF8.GetBytes($text)
                } else {
                    $bytes = [IO.File]::ReadAllBytes($file)
                }
                $writer.Write($bytes, 0, $bytes.Length)
            } finally { $writer.Dispose() }
        }
    } finally {
        $archive.Dispose()
        $archiveStream.Dispose()
    }

    $iconPath = Join-Path $buildDir 'KUMP.ico'
    $logo = [Drawing.Bitmap]::new((Join-Path $dist 'assets/ui/kump.png'))
    try {
        $icon = [Drawing.Icon]::FromHandle($logo.GetHicon())
        $iconFile = [IO.File]::Create($iconPath)
        try { $icon.Save($iconFile) } finally { $iconFile.Dispose(); $icon.Dispose() }
    } finally { $logo.Dispose() }

    $launcher = Join-Path $buildDir 'KUMP-Website.exe'
    $source = Join-Path $PSScriptRoot 'WindowsLauncher.cs'
    & $compiler /nologo /target:winexe /platform:anycpu /optimize+ /warnaserror+ "/out:$launcher" "/win32icon:$iconPath" `
        "/resource:$archivePath,KumpSite.zip" /reference:System.IO.Compression.dll `
        /reference:System.IO.Compression.FileSystem.dll /reference:System.Windows.Forms.dll $source
    if ($LASTEXITCODE -ne 0) { throw "Windows launcher compilation failed ($LASTEXITCODE)." }
    [void][IO.Directory]::CreateDirectory($outputDir)
    $outputPath = Join-Path $outputDir 'KUMP-Website.exe'
    [IO.File]::Copy($launcher, $outputPath, $true)
    Write-Output "Built $outputPath"
} finally {
    [IO.Directory]::Delete($buildDir, $true)
}
