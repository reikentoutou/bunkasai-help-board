import test from 'node:test';
import assert from 'node:assert/strict';
import { filterPosts, postStatus } from '../site/assets/board.mjs';

const now = new Date('2026-11-27T13:00:00+09:00');
const posts = [
  { title: '看板の色塗り', body: '絵の具で仕上げます', category: 'help', deadline: '2026-11-27T16:00', resolved: false },
  { title: 'ペンを貸してください', body: '看板用です', category: 'lend', deadline: '2026-11-27T18:00', resolved: true },
  { title: '机を運びたい', body: '教室を片付けます', category: 'help', deadline: '2026-11-27T13:00', resolved: false },
];

test('受付中の判定に日本時間の締切を使い、同時刻と解決済みを除く', () => {
  assert.deepEqual(posts.map(post => postStatus(post, now)), ['open', 'resolved', 'expired']);
});

test('カテゴリ、検索語、受付状況を組み合わせて絞り込む', () => {
  assert.deepEqual(filterPosts(posts, { category: 'help', search: '　看板 ', openOnly: true }, now), [posts[0]]);
  assert.deepEqual(filterPosts(posts, { category: 'all', search: '看板' }, now), posts.slice(0, 2));
});
