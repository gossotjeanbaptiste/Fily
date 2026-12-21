// Page Identifier : vrai format des fichiers déposés, lu dans leur contenu par /api/detect (début et fin seulement).
function verdict(t) {
  if (!t.ext) return { titre: "Format non reconnu par Fily.", detail: "" };
  const ext = t.ext.toUpperCase();
  const titre = !t.mismatch ? `C'est bien un ${ext}.`
    : t.declared ? `C'est un ${ext}, nommé .${t.declared}.` : `C'est un ${ext}, sans extension.`;
  const cibles = t.targets.filter((x) => x !== t.ext && !SYNONYMES.includes(x)).map((x) => x.toUpperCase());
  return { titre, detail: t.error || (cibles.length ? `Peut devenir : ${cibles.join(", ")}` : "") };
}

function compterId() {
  const n = $("#rows-id").children.length;
  $("#count-id").textContent = n;
  $("#list-id").classList.toggle("has-files", n > 0);
  $("#clear-id").disabled = !n;
}

function identifier(files) {
  for (const file of files) {
    const el = $("#row-id").content.firstElementChild.cloneNode(true);
    el.querySelector(".name").textContent = file.name;   // nom venu du fichier : jamais en HTML
    el.querySelector(".meta").textContent = fmtSize(file.size);
    el.querySelector(".rm").onclick = () => { el.remove(); compterId(); };
    $("#rows-id").append(el);
    detect(file).then((t) => {
      const v = verdict(t);
      el.dataset.family = t.family || "";
      el.querySelector(".thumb").textContent = (t.ext || "?").slice(0, 4).toUpperCase();
      el.querySelector(".verdict b").textContent = v.titre;
      el.querySelector(".verdict span").textContent = v.detail;
      el.classList.add(!t.ext ? "inconnu" : t.mismatch ? "faux" : "juste");
    }).catch((e) => {
      el.querySelector(".verdict b").textContent = e.message;
      el.classList.add("inconnu");
    });
  }
  compterId();
}

$("#picker-id").onchange = (e) => { identifier([...e.target.files]); e.target.value = ""; };
$("#clear-id").onclick = () => { $("#rows-id").textContent = ""; compterId(); };
