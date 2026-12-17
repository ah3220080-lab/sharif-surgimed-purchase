# Sharif Surgimed Hospital — Online Purchase Register

A single-admin web application for recording supplier invoices with multiple line items, automatic totals, paid/unpaid status, dashboard totals, and CSV export (opens in Excel).

## Deploy on Render

1. Create a PostgreSQL database in Render (or another PostgreSQL provider) and copy its **internal/external database URL** as appropriate.
2. Create a new **Web Service** on Render and connect this GitHub repository.
3. Render detects `render.yaml`. Set the environment variables:
   - `ADMIN_PASSWORD`: choose a strong private password (do not commit it to GitHub).
   - `DATABASE_URL`: PostgreSQL connection URL.
   - `SECRET_KEY`: generated automatically by the blueprint.
4. Deploy. Open the service URL and sign in with username `admin` and the password you set in Render.

## Important

- No default password is stored in this repository. The admin password must be set privately in hosting settings.
- Use PostgreSQL for hosted use. The SQLite fallback is for local testing only; ephemeral hosting disks may lose SQLite data.
- Enable database backups and restrict access. Do not enter real patient-identifying or confidential hospital data until hosting, HTTPS, access controls, and backup/restore have been verified.
- CSV export can be opened in Microsoft Excel.
