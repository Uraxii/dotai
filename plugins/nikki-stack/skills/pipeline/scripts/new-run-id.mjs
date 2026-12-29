// Usage: node new-run-id.mjs WORKFLOW SHORT_NAME
const [workflow, shortName] = process.argv.slice(2);
const [date, time] = new Date().toLocaleString('sv-SE').split(' ');
console.log(`${date}-${time.slice(0, 5).replace(':', '')}-${workflow}-${shortName}`);
