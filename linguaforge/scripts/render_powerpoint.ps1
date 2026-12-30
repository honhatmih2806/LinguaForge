param([Parameter(Mandatory=$true)][string]$Plan)
$ErrorActionPreference = 'Stop'
$taskRenderItems = Get-Content -LiteralPath $Plan -Raw -Encoding UTF8 | ConvertFrom-Json
$taskPowerPoint = New-Object -ComObject PowerPoint.Application
$taskExistingCount = $taskPowerPoint.Presentations.Count
$taskWasVisible = [int]$taskPowerPoint.Visible
try {
    foreach ($taskRenderItem in $taskRenderItems) {
        if (Test-Path -LiteralPath $taskRenderItem.output) { continue }
        $taskPresentation = $null
        try {
            $taskPresentation = $taskPowerPoint.Presentations.Open([string]$taskRenderItem.path, -1, 0, 0)
            $taskPresentation.SaveAs([string]$taskRenderItem.output, 32)
            Write-Output ('Rendered PowerPoint document ' + $taskRenderItem.id)
        }
        catch {
            Write-Output ('Render failed for document ' + $taskRenderItem.id + ': ' + $_.Exception.Message)
        }
        finally {
            if ($null -ne $taskPresentation) { $taskPresentation.Close() }
        }
    }
}
finally {
    # Close only a newly created, hidden, empty automation instance.
    if ($taskExistingCount -eq 0 -and $taskWasVisible -eq 0 -and $taskPowerPoint.Presentations.Count -eq 0) { $taskPowerPoint.Quit() }
    [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($taskPowerPoint)
}
