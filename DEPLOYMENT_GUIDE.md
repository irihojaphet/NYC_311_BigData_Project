# Free deployment guide

## Architecture

- Neon: hosted PostgreSQL database
- Streamlit Community Cloud: deployed AI assistant
- Google AI Studio: Gemini API key
- Tableau Public: hosted dashboard
- GitHub: source repository used by Streamlit

## 1. Create Neon PostgreSQL

1. Create a free Neon account and a project.
2. Copy the PostgreSQL connection string.
3. Add `?sslmode=require` if it is not already present.
4. Put the connection string in local `.env` as `DATABASE_URL`.
5. Run the full pipeline and model commands from `RUN_GUIDE.md`.
6. Confirm the analytics view contains records.

For stronger security, create the read-only account using
`sql/create_readonly_role.sql.example`. Replace the placeholder password and
database name first. Use the read-only account's URL in Streamlit.

## 2. Create Gemini API key

1. Open Google AI Studio.
2. Create an API key.
3. Add it to local `.env` as `GEMINI_API_KEY`.
4. Never commit or screenshot the key.

## 3. Push to GitHub

```bash
git init
git add .
git status
git commit -m "Complete NYC 311 big data final project"
git branch -M main
git remote add origin YOUR_REPOSITORY_URL
git push -u origin main
```

Before committing, confirm `.env`, raw API caches and `.joblib` files do not
appear in `git status`.

## 4. Deploy Streamlit

1. Sign in to Streamlit Community Cloud with GitHub.
2. Choose **Create app**.
3. Select the repository and `main` branch.
4. Set the entry point to `app.py`.
5. Open **Advanced settings > Secrets**.
6. Add:

```toml
DATABASE_URL = "postgresql://READ_ONLY_USER:PASSWORD@HOST/DATABASE?sslmode=require"
GEMINI_API_KEY = "YOUR_KEY"
GEMINI_MODEL = "gemini-flash-latest"
TABLEAU_PUBLIC_URL = "YOUR_TABLEAU_URL"
GITHUB_REPOSITORY_URL = "YOUR_GITHUB_URL"
```

7. Deploy and test normal and unanswerable questions.
8. Open the link in an incognito browser before submission.

## 5. Publish Tableau

Use Tableau Public Desktop and `tableau/TABLEAU_BUILD_GUIDE.md`. Tableau Public
uses an extract embedded in the workbook, so it does not need access to the
Neon password.

## Troubleshooting

| Problem | Action |
|---|---|
| `password authentication failed` | Copy the full Neon connection string again and check special characters. |
| `SSL connection required` | Add `?sslmode=require` to `DATABASE_URL`. |
| API returns 429 | Wait briefly, use cached files, or add a free Socrata app token. |
| Gemini returns quota error | Confirm the selected model has free quota or change `GEMINI_MODEL` to an available Flash model. |
| Streamlit cannot import a package | Confirm it is listed in `requirements.txt`, then reboot the app. |
| Tableau map is empty | Use `is_map_valid = True` and assign latitude/longitude geographic roles. |
