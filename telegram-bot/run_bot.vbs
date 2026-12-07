Set shell = CreateObject("WScript.Shell")
shell.Run "cmd /c cd /d """ & Replace(WScript.ScriptFullName, WScript.ScriptName, "") & """ && call venv\Scripts\activate && python main.py", 0, False
