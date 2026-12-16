# Sleigh Your Truth

A Christmas tree where people say how they think the world should be.

**Visit:** https://sleigh-your-truth.globaltree.workers.dev/

## Found a bug?

Open the **Issues** tab and press **New issue**. It helps to include:

- What you were doing (walking, climbing, making a wish, petting...)
- What happened, and what you expected
- Your device and browser, for example "iPhone, Safari"
- A screenshot, if you can

Issues are public, so please leave out names and other personal details.

## Seen an unkind wish?

Don't post it here. Open the wish on the tree and press **Report this wish**.

## Run your own

1. In a new Supabase project, run `web/supabase-setup.sql` in the SQL Editor.
2. Replace the URL and publishable key in `web/config.js` with your own.
3. Run `python3 web/build.py`, then upload the `web/site` folder to any static host.
