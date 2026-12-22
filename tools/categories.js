// The library's categories, in the order the site shows them.
// Plus is the bigger versions listed in apps/plus.json, not in the catalog, so it comes first and stands apart.
module.exports = [
  ['plus', '✨', 'Plus'],
  ['games', '🎮', 'Games'], ['utilities', '🛠️', 'Utilities'], ['brain', '🧠', 'Brain & Learning'],
  ['creativity', '🎨', 'Creativity'], ['random', '🎲', 'Random & Fun'], ['explore', '🧭', 'Explore'],
  ['food', '🍽️', 'Food & Drink'], ['travel', '✈️', 'Travel'], ['lifestyle', '🏃', 'Lifestyle'],
  ['social', '👥', 'Social'], ['music', '🎵', 'Music & Sound'], ['stories', '📚', 'Stories'],
  ['business', '🏪', 'Business'], ['education', '🎓', 'Education'], ['puzzles', '🧩', 'Puzzles'],
  ['guides', '🗺️', 'Local Guides'],
].map(([id, icon, name]) => ({ id, icon, name }));
