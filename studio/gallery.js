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
    notice.textContent = groups.length ? "최근 실습부터 표시합니다. 그림을 누르면 원본이 열립니다." :
      "아직 저장된 그림이 없습니다. 첫 실습에서 두 링크를 조립한 후 터미널에서 아래 명령을 실행하세요.";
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
    notice.textContent = "결과를 불러올 수 없습니다. docker compose ps로 lab의 상태를 확인하세요.";
  }
}
document.querySelector("#refresh").addEventListener("click",loadResults);
loadResults();
