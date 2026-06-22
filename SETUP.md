# Ajith AI Terminal Profile — Setup

This package replaces the current Profile README with an AI-terminal design.

## What updates automatically

The daily workflow refreshes:

- Public repository count
- Followers
- Total stars and forks
- Recently updated/featured public repositories
- Repository descriptions and primary languages
- Aggregated programming-language percentages
- Last synchronization time
- Clickable project cards inside `README.md`

The following remain intentionally manual:

- Biography and title
- AI interests and learning goals
- Email, LinkedIn and location
- Technology stack labels
- Decorative focus/building/learning percentages

## Files to upload

Upload these items to the root of the existing public repository:

```text
README.md
assets/
scripts/
.github/
SETUP.md
```

The final repository should contain:

```text
ajith-sathyanandan/
├── .github/
│   └── workflows/
│       └── update-profile.yml
├── assets/
│   └── terminal-dashboard.svg
├── scripts/
│   └── update_profile.py
├── README.md
└── SETUP.md
```

## Run the first update

After uploading:

1. Open the repository.
2. Select the **Actions** tab.
3. Open **Update AI Terminal Profile**.
4. Select **Run workflow**.
5. Wait for the green check mark.
6. Return to the profile and refresh.

## If the workflow cannot push

Open:

```text
Repository → Settings → Actions → General
```

Under **Workflow permissions**, select:

```text
Read and write permissions
```

Save the setting and run the workflow again.

## Schedule

The workflow runs daily at approximately **9:05 AM IST**. Scheduled runs can
occasionally start later during periods of high GitHub Actions usage.

## Important GitHub limitation

The terminal dashboard is a generated SVG image. It updates automatically, but
the text inside that SVG is not individually clickable. The real repository
links below it are clickable and also update automatically.
