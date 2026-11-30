import type { Metadata, Viewport } from "next";
import "./globals.css";

// The <title> is set by the boot script below and by AppShell, in the active
// language. Declaring it here as well would make React re-apply the Persian
// one during hydration, undoing the English title.
export const metadata: Metadata = {
  description: "پرسش و پاسخ محلی از روی PDF، با ارجاع به شماره‌ی صفحه.",
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: [
    { media: "(prefers-color-scheme: light)", color: "#f7f6f3" },
    { media: "(prefers-color-scheme: dark)", color: "#16161a" },
  ],
};

/**
 * Runs before first paint so the page never flashes light before switching to
 * dark. Both the theme and the language direction live on <html>, which is also
 * what the CSS keys off (`:root[data-theme]`, `:root[dir="rtl"]`).
 */
const bootScript = `
(function () {
  try {
    var root = document.documentElement;
    // values are written by useStored() with JSON.stringify, so "dark" arrives
    // as '"dark"' — parse first and fall back to the raw string.
    function read(key) {
      var raw = localStorage.getItem(key);
      if (raw === null) return null;
      try { return JSON.parse(raw); } catch (e) { return raw; }
    }
    var theme = read("pa-theme");
    if (theme !== "light" && theme !== "dark") {
      theme = window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
    }
    root.dataset.theme = theme;
    var lang = read("pa-lang") === "en" ? "en" : "fa";
    root.lang = lang;
    root.dir = lang === "fa" ? "rtl" : "ltr";
    document.title =
      lang === "fa" ? "دستیار PDF — چت با فایل PDF" : "PDF Assistant — Chat with a PDF";
  } catch (e) {}
})();
`;

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="fa" dir="rtl" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: bootScript }} />
      </head>
      <body>{children}</body>
    </html>
  );
}
