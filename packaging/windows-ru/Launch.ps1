param([ValidateSet("install", "restore")][string]$Action)

$ErrorActionPreference = 'Stop'
try {
    $root = Join-Path ([Environment]::GetFolderPath('Desktop')) 'Pandrator'
    $entered = Read-Host "Папка Pandrator [$root]. Нажмите Enter, чтобы продолжить"
    if ($entered.Trim()) { $root = $entered.Trim().Trim('"') }
    $root = (Get-Item -LiteralPath $root).FullName
    function Assert-LocalPath([string]$Path) {
        $item = Get-Item -LiteralPath $Path
        while ($item.FullName -ne $root) {
            if (($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -or
                -not $item.FullName.StartsWith($root + '\', [StringComparison]::OrdinalIgnoreCase)) {
                throw ("Недопустимый путь к файлам Pandrator: " + $item.FullName)
            }
            $item = Get-Item -LiteralPath (Split-Path $item.FullName)
        }
    }
    $pointer = Join-Path $root 'app\current.json'
    if (Test-Path -LiteralPath $pointer -PathType Leaf) {
        Assert-LocalPath $pointer
        $active = Get-Content -LiteralPath $pointer -Raw -Encoding UTF8 | ConvertFrom-Json
        $bundle = (Get-Item -LiteralPath $active.path).FullName
        $versions = (Join-Path $root 'app\versions') + '\'
        if ($active.version -ne '0.13.0' -or
            -not $bundle.StartsWith($versions, [StringComparison]::OrdinalIgnoreCase)) {
            throw 'Активная версия или папка приложения отличается от Pandrator 0.13.0.'
        }
        Assert-LocalPath (Join-Path $bundle 'pandrator-release.json')
        $info = Get-Content -LiteralPath (Join-Path $bundle 'pandrator-release.json') -Raw -Encoding UTF8 | ConvertFrom-Json
        if ($info.product -ne 'pandrator' -or $info.version -ne '0.13.0') {
            throw 'Не удалось подтвердить версию Pandrator 0.13.0.'
        }
        $python = (Get-Item -LiteralPath (Join-Path $bundle $info.python)).FullName
        $app = (Get-Item -LiteralPath (Join-Path $bundle $info.application_root)).FullName
        if (-not $python.StartsWith($bundle + '\', [StringComparison]::OrdinalIgnoreCase) -or
            ($app -ne $bundle -and -not $app.StartsWith($bundle + '\', [StringComparison]::OrdinalIgnoreCase))) {
            throw 'Не удалось подтвердить расположение файлов приложения.'
        }
        $candidates = @(
            (Join-Path $app 'pandrator\web'),
            (Join-Path (Split-Path $python) 'Lib\site-packages\pandrator\web')
        )
    } else {
        $environment = Join-Path $root 'envs\pandrator_installer\.pixi\envs\default'
        $python = Join-Path $environment 'python.exe'
        $candidates = @((Join-Path $environment 'Lib\site-packages\pandrator\web'))
    }
    $web = @($candidates | Where-Object {
        Test-Path -LiteralPath (Join-Path $_ 'api.py') -PathType Leaf
    } | Select-Object -Unique)
    if ($web.Count -ne 1 -or -not (Test-Path -LiteralPath $python -PathType Leaf)) {
        throw 'Не удалось однозначно найти файлы Pandrator. Для проверки пришлите файл app\current.json из папки Pandrator.'
    }
    Assert-LocalPath $python
    Assert-LocalPath $web[0]
    $running = Get-CimInstance Win32_Process -Filter "Name = 'python.exe' OR Name = 'pythonw.exe'" |
        Where-Object { $_.ExecutablePath -and (Split-Path $_.ExecutablePath) -eq (Split-Path $python) }
    if ($running) {
        throw 'Pandrator ещё работает. Остановите его в менеджере и повторите.'
    }
    [Console]::OutputEncoding = [System.Text.Encoding]::UTF8
    & $python -I -B -X utf8 (Join-Path $PSScriptRoot 'update.py') $Action $web[0]
    exit $LASTEXITCODE
} catch {
    Write-Host $_.Exception.Message
    exit 1
}
