export function documentSummary(checks) {
  const documents=[...new Map(checks.filter(c=>c.id.startsWith('document:')).map(c=>[c.id,c])).values()];
  const matches=documents.filter(c=>c.status==='compatible').length;
  const failures=documents.filter(c=>c.status==='contradicted').length;
  const unknown=documents.filter(c=>c.status==='unknown').length;
  return documents.length?`${documents.length} documents | ${matches} match | ${failures} fail${unknown?` | ${unknown} unknown`:''}`:`${checks.filter(c=>c.expected).length} requirements`;
}
