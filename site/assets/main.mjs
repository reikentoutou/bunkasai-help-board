import { categories, filterPosts, japanDate, postStatus } from './board.mjs';
import { demoPosts } from './demo.mjs';

const $ = selector => document.querySelector(selector);
const template = $('#post-template');
const cards = $('#cards');
const results = $('#results');
const search = $('#search');
const openOnly = $('#open-only');
const editor = $('#editor');
const form = $('#post-form');
const formError = $('#form-error');
const submit = form.querySelector('[type=submit]');
const statusLabels = { open: '受付中', resolved: '解決済み', expired: '期限切れ' };

let posts = demoPosts;
let category = 'all';

function makeCard(post) {
  const card = template.content.firstElementChild.cloneNode(true);
  const status = postStatus(post);
  card.dataset.category = post.category;
  card.querySelector('.category').textContent = categories[post.category];
  const statusTag = card.querySelector('.status');
  statusTag.dataset.status = status;
  statusTag.textContent = statusLabels[status];
  card.querySelector('h3').textContent = post.title;
  card.querySelector('.card-body').textContent = post.body;
  const time = card.querySelector('time');
  time.dateTime = `${post.deadline}+09:00`;
  time.textContent = post.deadline.slice(5).replace('-', '/').replace('T', ' ');
  if (post.imageUrl) {
    card.querySelector('.card-image').hidden = false;
    card.querySelector('img').src = post.imageUrl;
  }
  return card;
}

function render(message = '') {
  const visible = filterPosts(posts, { category, search: search.value, openOnly: openOnly.checked });
  results.textContent = message || `${visible.length} 件`;
  cards.replaceChildren(...visible.map(makeCard));
  if (!visible.length) {
    const empty = document.createElement('p');
    empty.className = 'empty';
    empty.textContent = '該当する投稿はありません。';
    cards.append(empty);
  }
}

$('#categories').addEventListener('click', event => {
  const button = event.target.closest('button[data-category]');
  if (!button) return;
  category = button.dataset.category;
  for (const option of $('#categories').querySelectorAll('button')) {
    option.setAttribute('aria-pressed', String(option === button));
  }
  render();
});
search.addEventListener('input', () => render());
openOnly.addEventListener('change', () => render());

async function loadBoard() {
  if (location.pathname.startsWith('/demo/')) return;
  try {
    const response = await fetch('/api/posts', { headers: { Accept: 'application/json' } });
    if (!response.ok) return;
    const data = await response.json();
    if (!Array.isArray(data.posts)) return;
    posts = [...data.posts, ...demoPosts];
    $('#mode-label').textContent = '公開掲示板';
    $('#image-field').hidden = !data.imagesEnabled;
    $('.open-editor').hidden = false;
    render();
  } catch {
    // The standalone static release continues to display sample posts.
  }
}

$('.open-editor').addEventListener('click', () => {
  form.elements.deadline.min = japanDate(new Date());
  formError.hidden = true;
  editor.showModal();
});
$('#close-editor').addEventListener('click', () => editor.close());
form.addEventListener('submit', async event => {
  event.preventDefault();
  formError.hidden = true;
  submit.disabled = true;
  try {
    const response = await fetch('/api/posts', { method: 'POST', body: new FormData(form) });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || '投稿を保存できませんでした。');
    posts.unshift(data.post);
    form.reset();
    search.value = '';
    openOnly.checked = false;
    $('#categories [data-category="all"]').click();
    editor.close();
    render('投稿しました。');
    $('#posts').scrollIntoView({ block: 'start' });
  } catch (error) {
    formError.textContent = error instanceof SyntaxError || error instanceof TypeError
      ? '通信に失敗しました。しばらくしてから再試行してください。' : error.message;
    formError.hidden = false;
  } finally {
    submit.disabled = false;
  }
});

render();
loadBoard();
