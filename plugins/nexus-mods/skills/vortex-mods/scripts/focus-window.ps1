param(
    [Parameter(Mandatory = $true)][string]$ProcessName,
    [string]$TitleLike = '*'
)

Add-Type @"
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Text;

public class VortexWindow {
    public delegate bool EnumWindow(IntPtr window, IntPtr data);

    [DllImport("user32.dll")] public static extern bool EnumWindows(EnumWindow callback, IntPtr data);
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr window, out uint process);
    [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr window);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)]
    public static extern int GetWindowText(IntPtr window, StringBuilder title, int size);
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr window);

    public IntPtr Handle { get; private set; }
    public string Title { get; private set; }

    public static List<VortexWindow> Find(uint processId) {
        var windows = new List<VortexWindow>();
        EnumWindows((window, data) => {
            uint owner;
            GetWindowThreadProcessId(window, out owner);
            if (owner == processId && IsWindowVisible(window)) {
                var title = new StringBuilder(256);
                GetWindowText(window, title, title.Capacity);
                windows.Add(new VortexWindow { Handle = window, Title = title.ToString() });
            }
            return true;
        }, IntPtr.Zero);
        return windows;
    }
}
"@

$windows = foreach ($process in Get-Process -Name $ProcessName -ErrorAction SilentlyContinue) {
    [VortexWindow]::Find([uint32]$process.Id)
}
$target = $windows | Where-Object { $_.Title -like $TitleLike } | Select-Object -First 1
if (-not $target) {
    Write-Error "No visible window for '$ProcessName' matches '$TitleLike'."
    exit 1
}
if (-not [VortexWindow]::SetForegroundWindow($target.Handle)) {
    Write-Error "Windows did not give focus to '$($target.Title)'."
    exit 1
}
"Focus: $($target.Title)"
