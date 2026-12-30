"use strict";

const $ = (id) => document.getElementById(id);
const token = new URLSearchParams(location.search).get("token") || "";

async function api(name, data = {}) {
  let response;
  try {
    response = await fetch(`/api/${name}`, {
      method: "POST",
      headers: { "X-Token": token },
      body: JSON.stringify(data),
    });
  } catch {
    throw new Error("The app has stopped. Start it again to continue.");
  }
  const result = await response.json();
  if (!response.ok) throw new Error(result.error);
  return result;
}

function showMessage(text, isError = true) {
  $("message").textContent = text;
  $("message").classList.toggle("bad", isError);
  $("message").hidden = !text;
}

function statusText(item) {
  switch (item.status) {
    case "waiting": return "Waiting";
    case "starting": return "Starting";
    case "downloading":
      return item.percent === null ? "Downloading" : `${Math.round(item.percent)}%`;
    case "converting": return "Converting";
    case "failed": return "Failed";
    case "cancelled": return "Cancelled";
  }
  if (!item.saved) return "Already in folder";
  return item.saved > 1 ? `Saved ${item.saved} MP3s` : "Saved";
}

function itemRow(item) {
  const li = document.createElement("li");
  li.className = item.status;

  const head = document.createElement("div");
  head.className = "head";
  const title = document.createElement("span");
  title.className = "title";
  title.textContent = item.title || item.url;
  title.title = item.url;
  const status = document.createElement("span");
  status.className = "status";
  status.textContent = statusText(item);
  head.append(title, status);
  li.append(head);

  if (["starting", "downloading", "converting"].includes(item.status)) {
    const bar = document.createElement("progress");
    bar.max = 100;
    if (item.percent !== null) bar.value = item.percent;
    bar.setAttribute("aria-label", "Progress");
    li.append(bar);
  }
  if (item.error) {
    const error = document.createElement("p");
    error.className = "error";
    error.textContent = item.error;
    li.append(error);
  }
  return li;
}

function summaryText(state) {
  const count = (status) => state.items.filter((i) => i.status === status).length;
  const total = state.items.length;
  const finished = count("done") + count("failed");
  if (state.cancelling) return "Cancelling…";
  if (state.running) return `${finished} of ${total} finished`;
  const parts = [`${count("done")} of ${total} done`];
  if (count("failed")) parts.push(`${count("failed")} failed`);
  if (count("cancelled")) parts.push(`${count("cancelled")} cancelled`);
  return `${parts.join(", ")}. Folder: ${state.folder}`;
}

let shown = "";

function render(state) {
  $("start").disabled = state.running;
  $("start").hidden = state.running;
  $("cancel").hidden = !state.running;
  $("cancel").disabled = state.cancelling;
  $("results").hidden = !state.items.length;
  if (!state.items.length) return;

  const summary = summaryText(state);
  if ($("summary").textContent !== summary) $("summary").textContent = summary;
  const key = JSON.stringify(state.items);
  if (key !== shown) {
    shown = key;
    $("items").replaceChildren(...state.items.map(itemRow));
  }
}

async function poll() {
  try {
    const state = await api("state");
    render(state);
    if (state.running) setTimeout(poll, 400);
  } catch (e) {
    showMessage(e.message);
  }
}

$("form").addEventListener("submit", async (event) => {
  event.preventDefault();
  showMessage("");
  $("start").disabled = true;
  try {
    const state = await api("start", {
      text: $("text").value,
      folder: $("folder").value,
      quality: Number($("quality").value),
      playlist: $("playlist").checked,
    });
    if (state.skipped.length) {
      showMessage(`Ignored, not a link: ${state.skipped.join(", ")}`, false);
    }
    render(state);
    setTimeout(poll, 200);
  } catch (e) {
    showMessage(e.message);
    $("start").disabled = false;
  }
});

$("cancel").addEventListener("click", async () => {
  try {
    render(await api("cancel"));
  } catch (e) {
    showMessage(e.message);
  }
});

// Only the desktop window has pywebview, and with it a folder picker
window.addEventListener("pywebviewready", () => {
  $("browse").hidden = false;
});

$("browse").addEventListener("click", async () => {
  const folder = await window.pywebview.api.choose_folder($("folder").value);
  if (folder) $("folder").value = folder;
});

async function init() {
  try {
    const config = await api("config");
    $("folder").value = config.folder;
    for (const quality of config.qualities) {
      $("quality").add(new Option(`${quality} kbps`, quality));
    }
    $("quality").value = config.quality;
    await poll();
  } catch (e) {
    showMessage(e.message);
    $("start").disabled = true;
  }
}

init();
