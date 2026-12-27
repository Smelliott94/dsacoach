# Progress and backups

By default, DSA Coach saves your progress in `personal_progress.sqlite`. Drafts stay in your browser.

## Export and restore

Use **Progress → Export** for a backup. **Restore** replaces all progress in the active database. Version 2 includes cards and saved interviews. Restoring a version 1 backup clears those newer records.

## Share progress across devices with Turso (optional)

1. Create an empty [Turso Cloud database](https://docs.turso.tech/quickstart) using the Turso engine. Get the database URL and a read/write token. With the Turso CLI, run these commands after signing in.

   ```sh
   turso db create dsacoach --tursodb
   turso db show --url dsacoach
   turso db tokens create dsacoach
   ```

2. After setup, on each device copy `.env.example` to `.env` in the project root and fill in `TURSO_DATABASE_URL` and `TURSO_AUTH_TOKEN`. Use the same database on both devices. Keep the token private.
3. **Already have local progress?** Stop the app and run `npm run progress:upload` once on the device with your history. This copies your progress to an empty database and leaves the local file intact. Skip this step if you're starting fresh.
4. Run `npm start` on each device. Look for **Saved to Turso** in the sidebar. Refresh an open tab to see changes from another device.

Turso requires an internet connection. If you previously set `COACH_DB`, unset it to enable Turso. To return to local storage, remove both Turso settings and restart. Export your shared progress first if you want to restore it locally.
