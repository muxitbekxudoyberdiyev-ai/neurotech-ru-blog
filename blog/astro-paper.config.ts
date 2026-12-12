import { defineAstroPaperConfig } from "./src/types/config";

export default defineAstroPaperConfig({
  site: {
    // Origin only; the /neurotech-ru-blog/ path comes from `base` in astro.config.ts.
    url: "https://muxitbekxudoyberdiyev-ai.github.io/",
    title: "NeuroTech RU",
    description:
      "Искусственный интеллект, нейросети и технологии простым языком. Будущее уже здесь.",
    author: "NeuroTech RU",
    profile: "https://github.com/muxitbekxudoyberdiyev-ai/neurotech-ru-blog",
    ogImage: "default-og.jpg",
    lang: "ru",
    timezone: "Europe/Moscow",
    dir: "ltr",
  },
  posts: {
    perPage: 8,
    perIndex: 6,
  },
  features: {
    lightAndDarkMode: true,
    dynamicOgImage: true,
    showArchives: true,
    showBackButton: true,
    // To show an "edit" link: { enabled: true, url: "https://github.com/muxitbekxudoyberdiyev-ai/neurotech-ru-blog/edit/main/blog/" }
    editPost: { enabled: false },
    search: "pagefind",
    toc: true,
  },
  // TODO: add Telegram once the channel exists.
  socials: [
    {
      name: "youtube",
      url: "https://www.youtube.com/@%D0%98%D0%98%D0%BA%D0%BE%D0%BD%D1%82%D0%B5%D0%BD%D1%82_23",
      linkTitle: "NeuroTech RU на YouTube",
    },
    {
      name: "github",
      url: "https://github.com/muxitbekxudoyberdiyev-ai/neurotech-ru-blog",
      linkTitle: "NeuroTech RU на GitHub",
    },
  ],
  shareLinks: [
    { name: "telegram", url: "https://t.me/share/url?url=", linkTitle: "Поделиться в Telegram" },
    { name: "whatsapp", url: "https://wa.me/?text=", linkTitle: "Поделиться в WhatsApp" },
    { name: "x", url: "https://x.com/intent/post?url=", linkTitle: "Поделиться в X" },
    {
      name: "mail",
      url: "mailto:?subject=%D0%A1%D1%82%D0%B0%D1%82%D1%8C%D1%8F%20NeuroTech%20RU&body=",
      linkTitle: "Отправить по почте",
    },
  ],
});
