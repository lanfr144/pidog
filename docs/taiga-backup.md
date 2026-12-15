# Daily Taiga backup

Rule (CLAUDE.md): when Taiga is used, export it every day. The name carries the day of the week, 0 to 6 (0 = Sunday, like
`date +%w`), so seven versions are kept and each one is overwritten a week later.

- Script: `scripts/taiga_daily.sh` calls `python3 scripts/export_taiga.py --backup-dir $DATA_DIR/taiga_backup`.
- Result: `$DATA_DIR/taiga_backup/taiga_<0..6>/{milestones,epics,userstories,tasks,wiki}.json` and the log `taiga_daily.log`
  (default `DATA_DIR=~/pidog_data`). Outside Git: `specs/tasks.md` and `docs/taiga/` are not touched.
- The backup is written only after Taiga has answered in full: if the network or the token fails, the copy of that weekday stays as it was.
- Needs `TAIGA_URL`, `TAIGA_PROJECT` and `TAIGA_TOKEN` in `.env` (the token comes from the browser, `localStorage.token`; when it
  expires the log says `TAIGA_TOKEN is empty` or the request is refused: copy a new one). Nothing is printed unfiltered: the
  output goes through `scripts/infra_guard.py --filter`.

## Windows Task Scheduler (three runs a day: 08:00, 12:00, 20:00)

In a Windows command prompt (cmd), once. No quotes inside the command: the script finds the repository by itself
(`/home/lanfr144/pidog` is the clone in WSL; change it if your WSL user or folder differs).

```bat
schtasks /Create /TN "PiDog Taiga 0800" /SC DAILY /ST 08:00 /TR "wsl.exe -e bash /home/lanfr144/pidog/scripts/taiga_daily.sh" /F
schtasks /Create /TN "PiDog Taiga 1200" /SC DAILY /ST 12:00 /TR "wsl.exe -e bash /home/lanfr144/pidog/scripts/taiga_daily.sh" /F
schtasks /Create /TN "PiDog Taiga 2000" /SC DAILY /ST 20:00 /TR "wsl.exe -e bash /home/lanfr144/pidog/scripts/taiga_daily.sh" /F
```

Check what was stored: `schtasks /Query /TN "PiDog Taiga 0800" /V /FO LIST` (lines "Task To Run" and "Last Result"; 0 = success).

The three runs of one day write the same folder, so the last one wins. Test now: `schtasks /Run /TN "PiDog Taiga 0800"`, then in WSL
`ls ~/pidog_data/taiga_backup/ && tail -3 ~/pidog_data/taiga_backup/taiga_daily.log`.
If the PC was off at the planned time: Task Scheduler, the task, Settings, "Run task as soon as possible after a scheduled start is missed".
Remove: `schtasks /Delete /TN "PiDog Taiga 0800" /F` (same for 1200 and 2000).

## The token expires

`TAIGA_TOKEN` is the token of the browser session. When Taiga answers `HTTP Error 401: Unauthorized` (the export and the daily backup both fail; the log
`$DATA_DIR/taiga_backup/taiga_daily.log` shows it), get a new one: sign in to Taiga in the browser, open the console (F12), type
`localStorage.token`, copy the value without the quotes into the line `TAIGA_TOKEN=` of `.env` (never in the chat, never in Git), then run
`bash scripts/taiga_daily.sh` once: it must print `backup: 35 stories, 148 tasks -> taiga_<day>`. It happened between 2026-12-10 and 2026-12-14.
