// Sends "a new gift arrived" to the tree owner's phones.
export function makePush(webpush, { publicKey, privateKey, subject }) {
  return async (doc, gift, origin) => { const g = doc.gifts.find(x => x.id === gift), body = JSON.stringify({ title: `${g?.name || 'Someone'} left a gift under ${doc.name}`, body: 'Tap to open it and read the message.', url: `${origin}/?t=${doc.id}#inbox`, tag: 'gift-' + gift });
    await Promise.allSettled(doc.push.map(s => webpush.sendNotification(s, body, { TTL: 86400, urgency: 'normal', timeout: 5000, vapidDetails: { subject: origin.startsWith('https://') ? origin : subject, publicKey, privateKey } }))); };
}
