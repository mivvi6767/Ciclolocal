# Frontend restore point

Created November 29, 2026 before any frontend redesign changes.

| Item | Verified value |
| --- | --- |
| Checkpoint commit | `8444f0d1f59571cac85838082943a2a8a976e6ad` |
| Backup branch | `backup/frontend-before-pink-redesign` |
| Annotated tag | `frontend-before-pink-redesign` |
| Redesign branch | `redesign/soft-pink` |
| Git bundle | `C:\Users\kaitt\Documents\CicloLocal-restore-20261129-1302\ciclolocal-frontend-restore.bundle` |
| Frontend source archive | `C:\Users\kaitt\Documents\CicloLocal-restore-20261129-1302\ciclolocal-frontend-source.zip` |
| Recovery checkout | `C:\Users\kaitt\Documents\CicloLocal-restore-20261129-1302\verified-recovery` |
| Before-and-after gallery | `C:\Users\kaitt\Documents\CicloLocal-restore-20261129-1302\visual-review\visual-review.html` |

The checkpoint includes the working Next.js site and Expo app, public assets, translations, styles, configurations, shared API-client package, lockfile, browser tests, deployment frontend files and existing user changes to `.gitignore` and editor settings. Build output, local databases, environment secrets and installed dependencies are excluded. All 103 source ZIP entries matched the selected Git tree paths and passed CRC validation. A clean clone from the bundle checked out the full checkpoint hash and passed `git fsck --no-dangling`. History review found no secret environment files or matches for the credential patterns checked. Original screenshots were taken at 390 and 1440 px before source changes.

| File | SHA-256 |
| --- | --- |
| Bundle | `72e4ace73720ae2e6ef541aa13c7f75a485d724bab1b383e87432e94a3f414ee` |
| Source ZIP | `ad7fd519e59d085764d88e340b506710430cd1ce0bd764aba507e3e27d9828c0` |

## Preview and recover

These PowerShell examples assume `git`, Node 22, and npm are available. Inspect `git status --short` before a branch switch or targeted restore. Commit any in-progress changes you want to retain before restoring tracked paths.

Open the original branch in the existing checkout:

```powershell
git switch backup/frontend-before-pink-redesign
```

To preview alongside ongoing work, create a linked worktree outside the project directory, then follow the [isolated same-origin demo](../README.md#optional-same-origin-fictional-preview) in that checkout. Use an isolated seeded SQLite demo and a separate port for the original (`$env:PUBLIC_PORT = '3212'`). The original site will be at `http://127.0.0.1:3212/site/` and the app at `http://127.0.0.1:3212/`.

```powershell
git worktree add --detach ..\CicloLocal-original frontend-before-pink-redesign
Set-Location ..\CicloLocal-original
npm ci
```

To restore frontend code only on a fresh branch based on your current history, use:

```powershell
git switch -c restore/original-frontend
git diff frontend-before-pink-redesign -- apps/web apps/mobile
git restore --source=frontend-before-pink-redesign --worktree -- apps/web apps/mobile
git diff -- apps/web apps/mobile
```

The targeted restore leaves later backend changes and the current shared API contract in place. A detached verification worktree started at `337de3e`. After applying these steps, Git confirmed that `apps/web` and `apps/mobile` matched the backup tag and `backend` matched the worktree's original `HEAD`. The archive also holds the original root lockfile and shared client if needed for a standalone rebuild. Restore those only after reviewing compatibility with the retained backend.

Recover in a fresh directory from the bundle:

```powershell
$bundle = 'C:\Users\kaitt\Documents\CicloLocal-restore-20261129-1302\ciclolocal-frontend-restore.bundle'
git clone --branch backup/frontend-before-pink-redesign $bundle ..\CicloLocal-recovered
git -C ..\CicloLocal-recovered rev-parse HEAD
git -C ..\CicloLocal-recovered fsck --no-dangling
```
