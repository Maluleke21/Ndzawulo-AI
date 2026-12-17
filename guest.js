// Browser-only notebook shared by the two hosted interfaces on the same origin.
const GuestBook = (() => {
  const key = "ndzawulo.guest.v1";
  function read() {
    const data = JSON.parse(localStorage.getItem(key) || '{"revision":0,"notes":[]}');
    if (!Array.isArray(data.notes) || !Number.isSafeInteger(data.revision))
      throw Error("This browser's notebook could not be read.");
    return data;
  }
  function write(book) {
    const commit = () => {
      if (read().revision !== book.revision)
        throw Error("Another tab changed the notebook. Refresh before saving.");
      const revision = book.revision + 1;
      try {
        localStorage.setItem(key, JSON.stringify({revision, notes: book.notes}));
      } catch {
        throw Error("Browser storage unavailable or full. Export your notes before leaving.");
      }
      return {revision};
    };
    return navigator.locks ? navigator.locks.request(key, commit) : commit();
  }
  async function request(path, method, body) {
    if (path === "/notebook") return method === "GET" ? read() : write(body);
    if (path !== "/analyse") throw Error("Invalid guest action");
    const result = await fetch("/guest/analyse", {
      method:"POST", credentials:"omit",
      headers:{"Content-Type":"application/json"},body:JSON.stringify(body)
    });
    if (!result.ok) throw Error(result.status === 429 ? "Please try again in a minute." : "Check your note and date, then retry.");
    return result.json();
  }
  async function copy(notes, save) {
    let source;
    try { source = read().notes; } catch { return alert("Guest storage unavailable."); }
    const existing = new Set(notes.map(n=>JSON.stringify([n.base,n.raw||n.summary])));
    const additions = source.filter(n=>!existing.has(JSON.stringify([n.base,n.raw||n.summary])));
    if (!additions.length) return alert("No new guest entries to copy.");
    if (!confirm("Copy "+additions.length+" guest entries from this browser into the signed-in cloud notebook? Only continue on your own device. Local copies will remain.")) return;
    notes.unshift(...additions);
    if (await save()) alert("Copied to your cloud notebook. Existing entries were left unchanged.");
  }
  return {request,copy};
})();
