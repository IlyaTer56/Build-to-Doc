$ErrorActionPreference = 'Stop'
$sourcePath = 'C:\feature-reverse\reports\skill-tree\feature-document.docx'
$pdfPath = 'C:\feature-reverse\work\docx-qa\feature-document.pdf'
New-Item -ItemType Directory -Path 'C:\feature-reverse\work\docx-qa' -Force | Out-Null
$wordApp = $null
$featureDoc = $null
try {
    $wordApp = New-Object -ComObject Word.Application
    $wordApp.Visible = $false
    $wordApp.DisplayAlerts = 0
    $featureDoc = $wordApp.Documents.Open($sourcePath, $false, $true)
    $featureDoc.Repaginate()
    $pageCount = $featureDoc.ComputeStatistics(2)
    $featureDoc.ExportAsFixedFormat($pdfPath, 17)
    Write-Output "PDF exported: $pageCount pages"
} finally {
    if ($null -ne $featureDoc) { $featureDoc.Close(0) }
    if ($null -ne $wordApp -and $wordApp.Documents.Count -eq 0) { $saveChanges = 0; $wordApp.Quit([ref]$saveChanges) }
}
