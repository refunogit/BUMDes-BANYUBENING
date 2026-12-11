/* icons.js — set ikon SVG inline (offline, gaya stroke 1.75) */
(function () {
  "use strict";
  const P = {
    dashboard: '<rect x="3" y="3" width="7" height="9" rx="1.5"/><rect x="14" y="3" width="7" height="5" rx="1.5"/><rect x="14" y="12" width="7" height="9" rx="1.5"/><rect x="3" y="16" width="7" height="5" rx="1.5"/>',
    cart: '<circle cx="9" cy="20" r="1.4"/><circle cx="18" cy="20" r="1.4"/><path d="M2.5 3.5h2.2l2.3 11.2a1.6 1.6 0 0 0 1.6 1.3h8.9a1.6 1.6 0 0 0 1.6-1.3L21 7H6.1"/>',
    box: '<path d="M21 8.2v7.6a1.8 1.8 0 0 1-.94 1.58l-7 3.83a1.8 1.8 0 0 1-1.72 0l-7-3.83A1.8 1.8 0 0 1 3.4 15.8V8.2a1.8 1.8 0 0 1 .94-1.58l7-3.83a1.8 1.8 0 0 1 1.72 0l7 3.83A1.8 1.8 0 0 1 21 8.2Z"/><path d="M3.7 7.1 12 11.6l8.3-4.5"/><path d="M12 21V11.6"/>',
    receipt: '<path d="M5 2.8h14v18.4l-2.33-1.6-2.34 1.6L12 19.6l-2.33 1.6-2.34-1.6L5 21.2V2.8Z"/><path d="M8.5 7.5h7"/><path d="M8.5 11h7"/><path d="M8.5 14.5h4"/>',
    chart: '<path d="M3 3v18h18"/><path d="M7 15l3.4-4 3 2.6L19 7"/>',
    book: '<path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H20v15H6.5A2.5 2.5 0 0 0 4 20.5v-15Z"/><path d="M4 20.5A2.5 2.5 0 0 1 6.5 18H20v3H6.5A2.5 2.5 0 0 1 4 20.5Z"/><path d="M8 7h8"/><path d="M8 10.5h5"/>',
    scale: '<path d="M12 3v18"/><path d="M4 7h16"/><path d="M6 7l-2.6 6.2a3 3 0 0 0 5.2 0L6 7Z"/><path d="M18 7l-2.6 6.2a3 3 0 0 0 5.2 0L18 7Z"/><path d="M8 21h8"/>',
    calc: '<rect x="4" y="2.5" width="16" height="19" rx="2.2"/><path d="M8 6.5h8"/><path d="M8 11h.01M12 11h.01M16 11h.01M8 14.5h.01M12 14.5h.01M16 14.5h.01M8 18h.01M12 18h.01M16 18h.01"/>',
    wallet: '<path d="M20 7.5V6a2 2 0 0 0-2-2H5.5A2.5 2.5 0 0 0 3 6.5v11A2.5 2.5 0 0 0 5.5 20H18a2 2 0 0 0 2-2v-1.5"/><path d="M21 12h-4.2a2.3 2.3 0 0 0 0 4.6H21V12Z"/>',
    percent: '<path d="M19 5 5 19"/><circle cx="6.5" cy="6.5" r="2.2"/><circle cx="17.5" cy="17.5" r="2.2"/>',
    users: '<path d="M17 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9.5" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
    shield: '<path d="M12 22s8-3.6 8-10V5.5L12 2 4 5.5V12c0 6.4 8 10 8 10Z"/><path d="m9 12 2 2 4-4"/>',
    settings: '<circle cx="12" cy="12" r="3.2"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1Z"/>',
    search: '<circle cx="11" cy="11" r="7"/><path d="m21 21-4.35-4.35"/>',
    plus: '<path d="M12 5v14M5 12h14"/>',
    minus: '<path d="M5 12h14"/>',
    x: '<path d="M18 6 6 18M6 6l12 12"/>',
    check: '<path d="M20 6 9 17l-5-5"/>',
    "check-circle": '<circle cx="12" cy="12" r="9"/><path d="m8.5 12.2 2.4 2.4 4.6-4.9"/>',
    "alert-circle": '<circle cx="12" cy="12" r="9"/><path d="M12 8v4.5"/><path d="M12 16h.01"/>',
    "alert-triangle": '<path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z"/><path d="M12 9v4"/><path d="M12 17h.01"/>',
    info: '<circle cx="12" cy="12" r="9"/><path d="M12 16v-4.5"/><path d="M12 8h.01"/>',
    "help-circle": '<circle cx="12" cy="12" r="9"/><path d="M9.2 9a2.8 2.8 0 0 1 5.5.9c0 1.9-2.8 2.8-2.8 2.8"/><path d="M12 17h.01"/>',
    chevron: '<path d="m7 10 5 5 5-5"/>',
    "chevron-right": '<path d="m9 6 6 6-6 6"/>',
    "chevron-left": '<path d="m15 6-6 6 6 6"/>',
    "chevron-down": '<path d="m6 9 6 6 6-6"/>',
    "chevron-up": '<path d="m18 15-6-6-6 6"/>',
    arrow: '<path d="M5 12h14"/><path d="m13 6 6 6-6 6"/>',
    "arrow-up": '<path d="M12 19V5"/><path d="m6 11 6-6 6 6"/>',
    "arrow-down": '<path d="M12 5v14"/><path d="m6 13 6 6 6-6"/>',
    "arrow-right-circle": '<circle cx="12" cy="12" r="9"/><path d="m10 8 4 4-4 4"/>',
    printer: '<path d="M6.5 9V3.5h11V9"/><rect x="3.5" y="9" width="17" height="8" rx="2"/><path d="M6.5 14h11v6.5h-11V14Z"/>',
    download: '<path d="M12 4v11"/><path d="m7.5 11 4.5 4.5 4.5-4.5"/><path d="M4.5 19.5h15"/>',
    upload: '<path d="M12 15V4"/><path d="m7.5 8 4.5-4.5L16.5 8"/><path d="M4.5 19.5h15"/>',
    save: '<path d="M19 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11l5 5v11a2 2 0 0 1-2 2Z"/><path d="M7 3v5h8"/><path d="M7 21v-7h10v7"/>',
    edit: '<path d="M11 4H5.5A2.5 2.5 0 0 0 3 6.5v12A2.5 2.5 0 0 0 5.5 21h12a2.5 2.5 0 0 0 2.5-2.5V13"/><path d="M18.4 2.6a2.1 2.1 0 0 1 3 3L12 15l-4 1 1-4 9.4-9.4Z"/>',
    trash: '<path d="M3.5 6h17"/><path d="M8.5 6V4.2A1.2 1.2 0 0 1 9.7 3h4.6a1.2 1.2 0 0 1 1.2 1.2V6"/><path d="M19 6l-.9 13.1a2 2 0 0 1-2 1.9H8.4a2 2 0 0 1-2-1.9L5.5 6"/><path d="M10 10.5v6M14 10.5v6"/>',
    eye: '<path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12Z"/><circle cx="12" cy="12" r="3"/>',
    "eye-off": '<path d="m3 3 18 18"/><path d="M10.6 5.1A10.8 10.8 0 0 1 12 5c6.4 0 10 7 10 7a17.6 17.6 0 0 1-3.2 4.1"/><path d="M6.6 6.6C3.8 8.4 2 12 2 12s3.6 7 10 7a9.7 9.7 0 0 0 5-1.3"/><path d="M9.9 9.9a3 3 0 0 0 4.2 4.2"/>',
    lock: '<rect x="4" y="10.5" width="16" height="10.5" rx="2.2"/><path d="M8 10.5V7a4 4 0 0 1 8 0v3.5"/>',
    logout: '<path d="M9 21H5.5A2.5 2.5 0 0 1 3 18.5v-13A2.5 2.5 0 0 1 5.5 3H9"/><path d="M16 17l5-5-5-5"/><path d="M21 12H9"/>',
    bell: '<path d="M18 8.5a6 6 0 0 0-12 0c0 7-3 8-3 8h18s-3-1-3-8"/><path d="M13.7 20a2 2 0 0 1-3.4 0"/>',
    sun: '<circle cx="12" cy="12" r="4.2"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
    moon: '<path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8Z"/>',
    menu: '<path d="M3.5 6h17M3.5 12h17M3.5 18h17"/>',
    store: '<path d="M3 9.5 4.6 4h14.8L21 9.5"/><path d="M3 9.5a3 3 0 0 0 5.6 1.5A3 3 0 0 0 14 11a3 3 0 0 0 5.5.4"/><path d="M4.5 12.5V21h15v-8.5"/><path d="M9.5 21v-5.5h5V21"/>',
    layers: '<path d="m12 2 9 4.8-9 4.8-9-4.8L12 2Z"/><path d="m3 12 9 4.8 9-4.8"/><path d="m3 16.9 9 4.8 9-4.8"/>',
    pencil: '<path d="M12 20h9"/><path d="M16.4 3.6a2.1 2.1 0 0 1 3 3L7.5 18.5l-4 1 1-4L16.4 3.6Z"/>',
    image: '<rect x="3" y="3.5" width="18" height="17" rx="2.2"/><circle cx="8.5" cy="9" r="1.8"/><path d="m21 15.5-5-5-8.5 8.5"/>',
    zap: '<path d="M13.5 2 4 14h6l-1.5 8L19 10h-6l.5-8Z"/>',
    smartphone: '<rect x="6.5" y="2" width="11" height="20" rx="2.5"/><path d="M11 18.5h2"/>',
    scan: '<path d="M4 8V5.5A1.5 1.5 0 0 1 5.5 4H8M16 4h2.5A1.5 1.5 0 0 1 20 5.5V8M20 16v2.5a1.5 1.5 0 0 1-1.5 1.5H16M8 20H5.5A1.5 1.5 0 0 1 4 18.5V16M4 12h16"/>',
    clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5.2l3.2 2"/>',
    calendar: '<rect x="3" y="4.5" width="18" height="17" rx="2.2"/><path d="M8 2.5v4M16 2.5v4M3 9.5h18"/>',
    filter: '<path d="M21 4H3l7 8.3V20l4-2v-5.7L21 4Z"/>',
    refresh: '<path d="M20.5 8A9 9 0 0 0 5 6.5L3 9"/><path d="M3 4v5h5"/><path d="M3.5 16A9 9 0 0 0 19 17.5l2-2.5"/><path d="M21 20v-5h-5"/>',
    grid: '<rect x="3" y="3" width="7" height="7" rx="1.4"/><rect x="14" y="3" width="7" height="7" rx="1.4"/><rect x="3" y="14" width="7" height="7" rx="1.4"/><rect x="14" y="14" width="7" height="7" rx="1.4"/>',
    list: '<path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"/>',
    qr: '<rect x="3" y="3" width="7" height="7" rx="1.2"/><rect x="14" y="3" width="7" height="7" rx="1.2"/><rect x="3" y="14" width="7" height="7" rx="1.2"/><path d="M14 14h3v3h-3zM19.5 14h1.5M14 19.5V21M19.5 19.5H21M17 17h.01"/>',
    "credit-card": '<rect x="2.5" y="5" width="19" height="14" rx="2.2"/><path d="M2.5 9.5h19"/><path d="M6 15h4"/>',
    tag: '<path d="M20.6 13.4 12 22 2 12V2h10l8.6 8.6a2 2 0 0 1 0 2.8Z"/><circle cx="7" cy="7" r="1.4"/>',
    receipt2: '<path d="M4 3h16v18l-2.7-1.8L14.7 21l-2.7-1.8L9.3 21l-2.6-1.8L4 21V3Z"/><path d="M8 8h8M8 12h8M8 16h5"/>',
    briefcase: '<rect x="2.5" y="7" width="19" height="13" rx="2.2"/><path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/><path d="M2.5 12.5h19"/>',
    building: '<rect x="4" y="2.5" width="16" height="19" rx="1.8"/><path d="M9 6.5h.01M15 6.5h.01M9 10.5h.01M15 10.5h.01M9 14.5h.01M15 14.5h.01M10 21.5v-3h4v3"/>',
    "file-text": '<path d="M14 2.5H6.5A2.5 2.5 0 0 0 4 5v14a2.5 2.5 0 0 0 2.5 2.5h11A2.5 2.5 0 0 0 20 19V8.5L14 2.5Z"/><path d="M14 2.5V8.5H20"/><path d="M8 13h8M8 17h5"/>',
    "file-spreadsheet": '<path d="M14 2.5H6.5A2.5 2.5 0 0 0 4 5v14a2.5 2.5 0 0 0 2.5 2.5h11A2.5 2.5 0 0 0 20 19V8.5L14 2.5Z"/><path d="M14 2.5V8.5H20"/><path d="M8 12h8v6H8z"/><path d="M8 15h8"/>',
    "file-pdf": '<path d="M14 2.5H6.5A2.5 2.5 0 0 0 4 5v14a2.5 2.5 0 0 0 2.5 2.5h11A2.5 2.5 0 0 0 20 19V8.5L14 2.5Z"/><path d="M14 2.5V8.5H20"/><path d="M8 16.5c2-3 4-3 5-1.5s-2 3.5-1 4.5"/>',
    "trending-up": '<path d="m3 17 6-6 4 4 8-8"/><path d="M15 7h6v6"/>',
    "trending-down": '<path d="m3 7 6 6 4-4 8 8"/><path d="M15 17h6v-6"/>',
    coins: '<ellipse cx="12" cy="6" rx="8" ry="3.2"/><path d="M4 6v5c0 1.8 3.6 3.2 8 3.2s8-1.4 8-3.2V6"/><path d="M4 11v5c0 1.8 3.6 3.2 8 3.2s8-1.4 8-3.2v-5"/>',
    "shield-check": '<path d="M12 22s8-3.6 8-10V5.5L12 2 4 5.5V12c0 6.4 8 10 8 10Z"/><path d="m8.5 12 2.3 2.3 4.7-4.8"/>',
    power: '<path d="M12 2v9"/><path d="M18.4 6.6a9 9 0 1 1-12.8 0"/>',
    splash: '<path d="M12 2.5c3.5 4.4 6 8 6 11.3A6 6 0 0 1 6 13.8c0-3.3 2.5-6.9 6-11.3Z"/>',
    "more-horizontal": '<circle cx="5" cy="12" r="1.3"/><circle cx="12" cy="12" r="1.3"/><circle cx="19" cy="12" r="1.3"/>',
    "external-link": '<path d="M18 13.5V19a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h5.5"/><path d="M15 3h6v6"/><path d="M10 14 21 3"/>',
    "rotate-ccw": '<path d="M3 3v6h6"/><path d="M3.5 9a9 9 0 1 1 2.6 9.5"/>',
    history: '<path d="M3 3v6h6"/><path d="M3.5 9a9 9 0 1 1 2.4 8.8"/><path d="M12 7.5V12l3 2"/>',
    "zoom-in": '<circle cx="11" cy="11" r="7"/><path d="m21 21-4.35-4.35"/><path d="M8 11h6M11 8v6"/>',
    wifi: '<path d="M2 8.8a15 15 0 0 1 20 0"/><path d="M5.5 12.5a10 10 0 0 1 13 0"/><path d="M9 16.2a5 5 0 0 1 6 0"/><path d="M12 20h.01"/>',
    "wifi-off": '<path d="m2 2 20 20"/><path d="M8.5 16.5a5 5 0 0 1 7 0"/><path d="M5 12.8a10 10 0 0 1 5.2-2.7"/><path d="M14 10.2a10 10 0 0 1 5 2.6"/><path d="M2 8.8a15 15 0 0 1 4.3-2.7"/><path d="M10.6 5.2a15 15 0 0 1 11.4 3.6"/>',
    truck: '<path d="M1.5 5.5h12v11h-12z"/><path d="M13.5 9h4l3 3.4V16h-7z"/><circle cx="5.5" cy="18.5" r="2"/><circle cx="17" cy="18.5" r="2"/>',
    package: '<path d="M16.5 9.4 7.5 4.2"/><path d="M21 16V8a2 2 0 0 0-1-1.7l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.7l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16Z"/><path d="M3.3 7 12 12l8.7-5"/><path d="M12 22V12"/>',
    droplet: '<path d="M12 2.5c3.5 4.4 6 8 6 11.3A6 6 0 0 1 6 13.8c0-3.3 2.5-6.9 6-11.3Z"/>',
    "sun-medium": '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
    sparkles: '<path d="m12 3 1.9 5.6L19.5 10l-5.6 1.9L12 17.5l-1.9-5.6L4.5 10l5.6-1.4L12 3Z"/><path d="M19 15.5 20 18l2.5 1-2.5 1-1 2.5-1-2.5-2.5-1 2.5-1 1-2.5Z"/>',
    "bar-chart": '<path d="M3 21h18"/><rect x="5" y="12" width="3.5" height="6" rx="1"/><rect x="10.2" y="8" width="3.5" height="10" rx="1"/><rect x="15.5" y="4" width="3.5" height="14" rx="1"/>',
    "pie-chart": '<path d="M21 12A9 9 0 1 1 12 3v9h9Z"/><path d="M16 3.6A9 9 0 0 1 20.4 8H16V3.6Z"/>',
    "banknote": '<rect x="2" y="6" width="20" height="12" rx="2"/><circle cx="12" cy="12" r="2.6"/><path d="M5.5 9.5h.01M18.5 14.5h.01"/>',
    "circle-dollar": '<circle cx="12" cy="12" r="9"/><path d="M12 7.5v9M14.6 9.4c-.6-.7-1.5-1-2.6-1-1.5 0-2.6.8-2.6 2 0 2.8 5.2 1.3 5.2 4.1 0 1.2-1.1 2-2.6 2-1.1 0-2-.3-2.6-1"/>',
    percent2: '<circle cx="7" cy="7" r="2.4"/><circle cx="17" cy="17" r="2.4"/><path d="M19 5 5 19"/>',

    // ── identitas unit usaha (masing-masing khas, bukan generik) ──
    atk: '<path d="M14.5 3.5 20.5 9.5"/><path d="m3 21 1.2-4.4a2 2 0 0 1 .52-.9L16.3 4.1a2 2 0 0 1 2.83 0l.77.77a2 2 0 0 1 0 2.83L8.3 19.3a2 2 0 0 1-.9.52L3 21Z"/><path d="m14.5 6.5 3 3"/>',
    "atk-pencil": '<path d="M16.5 3.5 20.5 7.5"/><path d="M4 20l1-4 9.6-9.6a2 2 0 0 1 2.8 0l1.2 1.2a2 2 0 0 1 0 2.8L9 19l-5 1Z"/><path d="m13.5 7.5 3 3"/><path d="M4 20h3"/>',
    fotocopy: '<rect x="7" y="3" width="10" height="6" rx="1.4"/><rect x="3" y="9" width="18" height="8" rx="2"/><path d="M7 17h10v4H7z"/><path d="M6 12.5h.01"/>',
    laminating: '<path d="M4 6.5A2.5 2.5 0 0 1 6.5 4h11A2.5 2.5 0 0 1 20 6.5v11A2.5 2.5 0 0 1 17.5 20h-11A2.5 2.5 0 0 1 4 17.5v-11Z"/><path d="M8 4v3.5M16 4v3.5"/><path d="M8 16.5V20M16 16.5V20"/><path d="m9.5 12 2 2 3.4-3.4"/>',
    banner: '<path d="M3 5.5A2.5 2.5 0 0 1 5.5 3h13A2.5 2.5 0 0 1 21 5.5v13A2.5 2.5 0 0 1 18.5 21h-13A2.5 2.5 0 0 1 3 18.5v-13Z"/><path d="M3 15.5 8 11l4.5 3.8L17 10l4 4"/><circle cx="15.5" cy="7.5" r="1.4"/>',
    listrik: '<path d="M13.5 2 4.8 13.2a.7.7 0 0 0 .55 1.13h5.1L9.4 21.4a.6.6 0 0 0 1.06.5l8.7-11.2a.7.7 0 0 0-.55-1.13h-5.1L14.5 2.5a.6.6 0 0 0-1-.5Z"/>',
    pulsa: '<rect x="6.5" y="2.5" width="11" height="19" rx="2.6"/><path d="M10.5 18.5h3"/><path d="M9.5 6.5h5"/><path d="M12 9.5v4M10 11.5h4"/>',
    water: '<path d="M12 2.7s5.4 5.9 5.4 9.6a5.4 5.4 0 0 1-10.8 0C6.6 8.6 12 2.7 12 2.7Z"/><path d="M9.4 12.8a2.7 2.7 0 0 0 2.7 2.7"/>',
    leaf: '<path d="M11 20A7 7 0 0 1 9.8 6.1C15.5 5 17 4.5 19 2c1 2 2 4.1 2 8 0 5.5-4.8 10-10 10Z"/><path d="M2 21c0-3 1.9-5.5 5-6.5"/>',
    crown: '<path d="M3 7.5 6.6 16h10.8L21 7.5l-4.6 3.2L12 4.5 7.6 10.7 3 7.5Z"/><path d="M6.6 19.5h10.8"/>',
    gem: '<path d="M6 3h12l3 5-9 13L3 8l3-5Z"/><path d="M3 8h18"/><path d="m9.5 3-2 5 4.5 13 4.5-13-2-5"/>',

    // ── ikon yang sebelumnya dipanggil tapi belum ada ──
    circle: '<circle cx="12" cy="12" r="8.5"/>',
    "dot-filled": '<circle cx="12" cy="12" r="4" fill="currentColor" stroke="none"/>',
    archive: '<rect x="3" y="4" width="18" height="5" rx="1.6"/><path d="M5 9v9.5A1.5 1.5 0 0 0 6.5 20h11A1.5 1.5 0 0 0 19 18.5V9"/><path d="M10 13h4"/>',
    database: '<ellipse cx="12" cy="5.5" rx="8" ry="3"/><path d="M4 5.5v6c0 1.66 3.58 3 8 3s8-1.34 8-3v-6"/><path d="M4 11.5v6c0 1.66 3.58 3 8 3s8-1.34 8-3v-6"/>',
  };
  const ALIASES = { "file-excel": "file-spreadsheet", dot: "circle" };

  /* Peta warna unit usaha (kolom units.color) → ikon khas unit tersebut. */
  const UNIT_ICONS = {
    emerald: "atk", sky: "fotocopy", amber: "laminating", violet: "banner",
    rose: "listrik", orange: "pulsa",
  };
  function forUnit(color) { return UNIT_ICONS[color] || "box"; }

  function svg(name, cls) {
    const key = P[name] ? name : (ALIASES[name] || "info");
    return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" class="${cls || "w-4 h-4"}">${P[key]}</svg>`;
  }
  function hydrate(root) {
    (root || document).querySelectorAll("[data-icon]").forEach(node => {
      if (node.dataset.hydrated === "1") return;
      const name = node.dataset.icon;
      const extra = node.getAttribute("data-icon-class") || "";
      node.innerHTML = svg(name, extra || "w-full h-full");
      if (!node.classList.contains("inline-flex") && !extra) {
        node.classList.add("inline-flex", "items-center", "justify-center");
      }
      node.dataset.hydrated = "1";
    });
  }
  window.icons = { svg, hydrate, set: P, forUnit, UNIT_ICONS };
  document.addEventListener("DOMContentLoaded", () => hydrate(document));
})();
