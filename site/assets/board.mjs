export const categories = { help: '募集', lend: '貸し借り', question: '質問' };

export function postStatus(post, now = new Date()) {
  if (post.resolved) return 'resolved';
  const deadline = new Date(`${post.deadline}+09:00`);
  return deadline > now ? 'open' : 'expired';
}

export function filterPosts(posts, { category = 'all', search = '', openOnly = false }, now = new Date()) {
  const query = search.trim().normalize('NFKC').toLocaleLowerCase('ja');
  return posts.filter(post =>
    (category === 'all' || post.category === category) &&
    (!openOnly || postStatus(post, now) === 'open') &&
    (!query || `${post.title} ${post.body}`.normalize('NFKC').toLocaleLowerCase('ja').includes(query))
  );
}

export function japanDate(date) {
  const parts = new Intl.DateTimeFormat('sv-SE', {
    timeZone: 'Asia/Tokyo', year: 'numeric', month: '2-digit', day: '2-digit',
    hour: '2-digit', minute: '2-digit'
  }).format(date);
  return parts.replace(' ', 'T');
}
