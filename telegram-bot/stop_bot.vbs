Set shell = CreateObject("WScript.Shell")
shell.Run "cmd /c taskkill /f /im python.exe", 0, False
