const results = document.querySelector("#results");
const notice = document.querySelector("#notice");
function make(tag, text) {
  const element = document.createElement(tag);
  if (text) element.textContent = text;
  return element;
}

async function loadResults() {
  try {
    const response = await fetch("/part02/index.json", {cache:"no-store"});
    if (!response.ok) throw new Error();
    const groups = await response.json();
    results.replaceChildren();
    notice.textContent = groups.length ? "Most recent first. Click an image to open it at full size." :
      "No images yet. Assemble the two links in Part 2, then run this command.";
    if (!groups.length) {
      results.append(make("pre","docker compose exec lab python part02/check.py links"));
    }
    for (const group of groups) {
      const section = make("section");
      const date = new Date(group.time * 1000);
      const header = make("header");
      header.append(make("h2",group.title),make("time",date.toLocaleString("ko-KR")));
      const grid = make("div");
      for (const name of group.files) {
        const link = make("a");
        link.href = "/part02/" + name;
        link.target = "_blank";
        link.rel = "noopener";
        const img = make("img");
        img.alt = group.title + " · " + name;
        img.src = link.href;
        link.append(img,make("span",name));
        grid.append(link);
      }
      section.append(header,grid);
      results.append(section);
    }
  } catch {
    notice.textContent = "Check the lab service with docker compose ps.";
  }
}
document.querySelector("#refresh").addEventListener("click",loadResults);
loadResults();
