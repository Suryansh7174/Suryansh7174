import fs from 'node:fs';

const OWNER = 'Suryansh7174';
const TOKEN = process.env.GH_TOKEN || '';

const headers = {
  Accept: 'application/vnd.github+json',
  'User-Agent': `${OWNER}-daily-pulse`,
};
if (TOKEN) {
  headers.Authorization = `Bearer ${TOKEN}`;
}

async function main() {
  const res = await fetch(
    `https://api.github.com/users/${OWNER}/repos?per_page=30&sort=pushed`,
    { headers }
  );
  if (!res.ok) {
    throw new Error(`GitHub API failed: ${res.status} ${res.statusText}`);
  }

  const repos = (await res.json())
    .filter((r) => !r.fork && r.name !== 'hydro-x-3d-model')
    .sort((a, b) => new Date(b.pushed_at).getTime() - new Date(a.pushed_at).getTime());

  const today = new Date().toISOString().slice(0, 10);
  const lines = [
    `# Daily Repository Pulse (${OWNER})`,
    '',
    `Last automated check: **${today}** (UTC)`,
    '',
    '| Repository | Language | Stars | Live Deployment | Last Push |',
    '| :--- | :--- | :---: | :--- | :--- |',
  ];

  for (const r of repos.slice(0, 10)) {
    const lang = r.language || 'Markdown';
    const home = r.homepage ? `[Live](${r.homepage})` : '—';
    const pushed = r.pushed_at ? r.pushed_at.slice(0, 10) : '—';
    lines.push(`| [${r.name}](${r.html_url}) | ${lang} | ${r.stargazers_count} | ${home} | ${pushed} |`);
  }

  lines.push('');
  lines.push('> Automated read-only status snapshot. Never modifies project codebases.');
  lines.push('');

  fs.writeFileSync('STATUS.md', lines.join('\n'), 'utf8');
  console.log(`Updated STATUS.md for ${today} across ${repos.length} repositories.`);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
