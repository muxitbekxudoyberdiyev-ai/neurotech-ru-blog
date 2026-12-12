import type { UIStrings } from "../types";

export default {
  nav: {
    home: "Главная",
    posts: "Статьи",
    tags: "Теги",
    about: "О проекте",
    archives: "Архив",
    search: "Поиск",
  },
  post: {
    publishedAt: "Опубликовано",
    updatedAt: "Обновлено",
    sharePostIntro: "Поделиться:",
    sharePostOn: "Поделиться в {{platform}}",
    sharePostViaEmail: "Отправить по почте",
    tagLabel: "Теги",
    backToTop: "Наверх",
    tableOfContents: "Содержание",
    goBack: "Назад",
    editPage: "Редактировать",
    previousPost: "Предыдущая статья",
    nextPost: "Следующая статья",
  },
  pagination: {
    prev: "Назад",
    next: "Вперёд",
    page: "Страница",
  },
  home: {
    socialLinks: "Мы в сети",
    featured: "Главное",
    recentPosts: "Свежие статьи",
    allPosts: "Все статьи",
  },
  footer: {
    copyright: "©",
    allRightsReserved: "Все права защищены.",
  },
  pages: {
    tagTitle: "Тег",
    tagDesc: "Все статьи с тегом",

    tagsTitle: "Теги",
    tagsDesc: "Все темы, о которых мы пишем.",

    postsTitle: "Статьи",
    postsDesc: "Все статьи NeuroTech RU.",

    archivesTitle: "Архив",
    archivesDesc: "Все статьи по датам.",

    searchTitle: "Поиск",
    searchDesc: "Найдите статью по любой теме…",
  },
  a11y: {
    skipToContent: "Перейти к содержимому",
    skipTableOfContents: "Пропустить содержание",
    openMenu: "Открыть меню",
    closeMenu: "Закрыть меню",
    toggleTheme: "Переключить тему",
    searchPlaceholder: "Искать статьи…",
    noResults: "Ничего не найдено",
    goToPreviousPage: "Предыдущая страница",
    goToNextPage: "Следующая страница",
  },
  notFound: {
    title: "404 — страница не найдена",
    message: "Такой страницы нет",
    goHome: "На главную",
  },
} satisfies UIStrings;
