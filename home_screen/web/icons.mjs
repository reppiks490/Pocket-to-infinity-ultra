/* Original line icons. Text labels accompany icon-only controls. */
const paths={
  home:'M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-7H9v7H4a1 1 0 0 1-1-1Z',
  tools:'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',
  studio:'M4 17 16.7 4.3a2.12 2.12 0 1 1 3 3L7 20l-4 1ZM14 7l3 3M13 20h8M6 3v6M3 6h6',
  files:'M3 5a1 1 0 0 1 1-1h5l2 3h9a1 1 0 0 1 1 1v11a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1ZM3 10h18',
  search:'M17.5 10.4a7.1 7.1 0 1 1-14.2 0 7.1 7.1 0 0 1 14.2 0ZM15.7 15.7l5.3 5.3',
  up:'M12 20V4M5 11l7-7 7 7',
  next:'M9 5l7 7-7 7',arrow:'M4 12h16M14 6l6 6-6 6',
  back:'M20 12H4m7-7-7 7 7 7',close:'M5 5l14 14M5 19 19 5',
  down:'M12 3v12m-5-5 5 5 5-5M4 15v4q0 2 2 2h12q2 0 2-2v-4',
  plus:'M12 4v16M4 12h16',done:'M4 12l5 5L20 6',play:'M6 4v16l14-8Z',stop:'M5 5h14v14H5Z',
  star:'M11 3C10 9 9 10 3 11c6 1 7 2 8 8 1-6 2-7 8-8-6-1-7-2-8-8ZM20 2v5m-2.5-2.5h5M19 16v6m-3-3h6',
  globe:'M2.5 12a9.5 9.5 0 1 0 19 0 9.5 9.5 0 0 0-19 0M2.5 12h19M12 2.5C6 9 6 15 12 21.5 18 15 18 9 12 2.5Z',
  sun:'M7 12a5 5 0 1 0 10 0 5 5 0 0 0-10 0M12 1v3m0 16v3M1 12h3m16 0h3M4 4l2 2m12 12 2 2M4 20l2-2M18 6l2-2',
  code:'M7 6l-6 6 6 6M17 6l6 6-6 6M14 3l-4 18',
  chart:'M4 20h16M6 16v-5m6 5V4m6 12V8',
  book:'M3 4h6q3 0 3 3 0-3 3-3h6v15h-6q-3 0-3 2 0-2-3-2H3ZM12 7v14',
  transfer:'M7 18h13l-4-4m4 4-4 4M17 6H4l4 4M4 6l4-4',
  orbit:'M15.5 12a3.5 3.5 0 1 1-7 0 3.5 3.5 0 0 1 7 0M5 6c2-3 10-4 14-1 5 4 3 12-2 15-6 4-14 1-15-5-1-4 1-6 3-6',
  external:'M6 18 18 6M6 6h12v12',
  info:'M2.5 12a9.5 9.5 0 1 1 19 0 9.5 9.5 0 0 1-19 0M12 10v6m0-10v.2',
  recent:'M3 4v6h6M3 10a9 9 0 1 1 1 7M12 7v5l3 2',
  copy:'M8 8h13v13H8zM4 16H3V3h13v1',share:'M12 15V2m-5 5 5-5 5 5M7 10H4v11h16V10h-3',
  folder:'M3 19V5h6l2 3h10v11H3ZM3 11h18',pin:'M6 3h12v18l-6-5-6 5Z',
  file:'M6 3h8l5 5v13H6ZM14 3v6h5M9 13h7m-7 4h5',
  addfile:'M6 3h8l5 5v13H6ZM14 3v6h5M9 15h7m-3.5-3.5v7',
  sliders:'M4 6h5m4 0h7M4 12h11m4 0h1M4 18h1m4 0h11M9 4v4m6 2v4M5 16v4',
  box:'M3 7l9-5 9 5v10l-9 5-9-5ZM3 7l9 5 9-5M12 12v10M8 4.5l9 5'
};
export function icon(name){
  return '<svg aria-hidden="true" class="icon" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="'+(paths[name]||paths.star)+'"/></svg>';
}
export function icons(root){
  for(const el of root.querySelectorAll('[data-icon]'))el.innerHTML=icon(el.dataset.icon);
}
