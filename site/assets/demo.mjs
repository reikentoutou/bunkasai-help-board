import { japanDate } from './board.mjs';

const deadline = (days, time) => {
  const date = new Date(Date.now() + days * 86_400_000);
  return `${japanDate(date).slice(0, 10)}T${time}`;
};

export const demoPosts = [
  { category: 'help', title: '看板の色塗りを手伝ってほしい', body: '放課後に看板を仕上げます。30分だけ参加できる人も歓迎です。', deadline: deadline(1, '16:30') },
  { category: 'lend', title: '大きなはさみを2本借りたい', body: '段ボールを切るために使います。使い終わったら当日中に返します。', deadline: deadline(2, '15:30') },
  { category: 'question', title: '予備の延長コードはどこ？', body: 'ステージ準備で1本足りません。備品の保管場所を知っていたら教えてください。', deadline: deadline(3, '12:45') },
  { category: 'help', title: 'ステージの椅子を並べる人を募集', body: '昼休みに体育館で作業します。4人ほど手伝ってもらえると助かります。', deadline: deadline(2, '12:50') },
  { category: 'lend', title: '余った養生テープを譲れます', body: '装飾が終わり、新品が2巻余りました。準備中の班にお渡しします。', deadline: deadline(1, '17:00'), resolved: true },
  { category: 'question', title: '模擬店メニューの掲示場所は？', body: '入口の案内板と教室の前、どちらに貼るか確認したいです。', deadline: deadline(-1, '15:30') },
];
