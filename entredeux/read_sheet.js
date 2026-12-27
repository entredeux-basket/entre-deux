// SPDX-License-Identifier: AGPL-3.0-or-later. Copyright (C) 2026 Mateo Bauvir, see NOTICE.

// Runs once the sheet of a match is open: the colours of both teams, and the address of the venue.
() => {
  const text = (node) => (node ? node.textContent.replace(/\s+/g, " ").trim() : "");
  const sheet = [...document.querySelectorAll(".modal")].find((modal) => modal.getClientRects().length);
  if (!sheet) return null;
  const kits = [...sheet.querySelectorAll(".team-name")].map((name) => [
    text(name),
    text(name.parentElement.querySelector(".team-main-colors")),
    text(name.parentElement.querySelector(".team-reserve-colors")),
  ]);
  return {
    title: text(sheet.querySelector(".modal-title")),
    kits,
    address: text(sheet.querySelector(".venue-address")),
  };
};
