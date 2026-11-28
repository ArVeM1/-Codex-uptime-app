$ErrorActionPreference = 'Stop'

try {
    [Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] > $null
    [Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime] > $null

    $xml = [Windows.Data.Xml.Dom.XmlDocument]::new()
    $xml.LoadXml('<toast><visual><binding template="ToastGeneric"><text>Codex</text><text>Task completed.</text></binding></visual></toast>')
    $toast = [Windows.UI.Notifications.ToastNotification]::new($xml)
    [Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier((Get-StartApps | Where-Object Name -eq 'Windows PowerShell' | Select-Object -First 1 -ExpandProperty AppID)).Show($toast)
} catch {
    # Notification failures should not prevent Codex from finishing its response.
    exit 0
}
