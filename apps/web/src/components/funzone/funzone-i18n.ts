import type { FunZoneCategory, FunZoneInterfaceLanguage } from "@/lib/funzone-api";

export interface FunZoneUiStrings {
  dir: "ltr" | "rtl";
  isUrduUi: boolean;
  brandTitle: string;
  heroGreeting: (name: string) => string;
  heroSub: string;
  points: string;
  stars: string;
  streak: string;
  completed: string;
  mediumLabel: string;
  uiLangLabel: string;
  contentLangNote: (medium: string, contentLang: string) => string;
  allCategories: string;
  categories: Record<FunZoneCategory, string>;
  continuePlaying: string;
  recommendedByZuno: string;
  dailyFeatured: string;
  recentAchievements: string;
  playNow: string;
  resume: string;
  backToFunzone: string;
  hint: string;
  pause: string;
  resumeBtn: string;
  restart: string;
  finish: string;
  score: string;
  accuracy: string;
  stage: string;
  difficulty: string;
  easy: string;
  medium: string;
  hard: string;
  timedMode: string;
  untimedMode: string;
  startGame: string;
  sessionComplete: string;
  earnedPoints: string;
  playAgain: string;
  historyTab: string;
  activitiesTab: string;
  verifiedTextbookBadge: string;
  generalBrainGameBadge: string;
  noHistory: string;
}

const EN_STRINGS: FunZoneUiStrings = {
  dir: "ltr",
  isUrduUi: false,
  brandTitle: "SmartStudy FunZone",
  heroGreeting: (name) => `Ready to Play & Learn, ${name}?`,
  heroSub:
    "Eight interactive, curriculum-aligned brain games, puzzles, diagrams & virtual science simulations with Zuno.",
  points: "Total Points",
  stars: "Stars Earned",
  streak: "Day Streak",
  completed: "Completed",
  mediumLabel: "Study Medium",
  uiLangLabel: "Interface",
  contentLangNote: (medium, contentLang) =>
    `Academic questions use ${contentLang === "urdu" ? "Urdu" : "English"} (${medium === "urdu" ? "Urdu Medium" : "English Medium"})`,
  allCategories: "All 8 Games",
  categories: {
    brain_games: "Brain Games",
    subject_challenges: "Subject Challenges",
    study_games: "Study Games",
    adventure_zone: "Adventure Zone",
    science_zone: "Science Zone",
  },
  continuePlaying: "Continue Playing",
  recommendedByZuno: "Zuno Recommends For You",
  dailyFeatured: "Daily Featured Challenge",
  recentAchievements: "Recent Achievements",
  playNow: "Play Now",
  resume: "Resume",
  backToFunzone: "Back to FunZone",
  hint: "Zuno Hint",
  pause: "Pause",
  resumeBtn: "Resume",
  restart: "Restart",
  finish: "Finish & Score",
  score: "Score",
  accuracy: "Accuracy",
  stage: "Progress",
  difficulty: "Difficulty",
  easy: "Easy",
  medium: "Medium",
  hard: "Hard",
  timedMode: "Timed Sprint",
  untimedMode: "Untimed Practice",
  startGame: "Start Activity",
  sessionComplete: "Activity Completed!",
  earnedPoints: "Points Awarded",
  playAgain: "Play Again",
  historyTab: "Play History",
  activitiesTab: "Explore Games",
  verifiedTextbookBadge: "Verified Syllabus Source",
  generalBrainGameBadge: "General Brain Game",
  noHistory: "No FunZone sessions played yet. Pick any game above to start earning stars!",
};

const UR_STRINGS: FunZoneUiStrings = {
  dir: "rtl",
  isUrduUi: true,
  brandTitle: "اسمارٹ اسٹڈی فن زون",
  heroGreeting: (name) => `کھیل کھیل میں سیکھنے کے لیے تیار ہیں، ${name}؟`,
  heroSub:
    "زونو کے ساتھ 8 انٹرایکٹو تعلیمی گیمز، پہیلیاں، ڈایاگرام اور محفوظ ورچوئل سائنس تجربات۔",
  points: "کل پوائنٹس",
  stars: "حاصل ستارے",
  streak: "مسلسل دن",
  completed: "مکمل گیمز",
  mediumLabel: "تعلیمی میڈیم",
  uiLangLabel: "انٹرفیس زبان",
  contentLangNote: (medium, contentLang) =>
    `نصابی سوالات ${contentLang === "urdu" ? "اردو" : "انگریزی"} میں آئیں گے (${medium === "urdu" ? "اردو میڈیم" : "انگلش میڈیم"})`,
  allCategories: "تمام 8 گیمز",
  categories: {
    brain_games: "ذہنی گیمز",
    subject_challenges: "مضامین کے چیلنج",
    study_games: "اسٹڈی گیمز",
    adventure_zone: "ایڈونچر زون",
    science_zone: "سائنس زون",
  },
  continuePlaying: "ادھوری گیم جاری رکھیں",
  recommendedByZuno: "زونو کی تجاویز",
  dailyFeatured: "آج کا خاص چیلنج",
  recentAchievements: "حالیہ کامیابیاں",
  playNow: "ابھی کھیلیں",
  resume: "جاری رکھیں",
  backToFunzone: "فن زون پر واپس",
  hint: "زونو اشارہ",
  pause: "وقفہ",
  resumeBtn: "جاری رکھیں",
  restart: "دوبارہ شروع",
  finish: "نتیجہ دیکھیں",
  score: "اسکور",
  accuracy: "درستگی",
  stage: "پیش رفت",
  difficulty: "مشکل کی سطح",
  easy: "آسان",
  medium: "درمیانہ",
  hard: "مشکل",
  timedMode: "ٹائمر کے ساتھ",
  untimedMode: "بغیر ٹائمر",
  startGame: "گیم شروع کریں",
  sessionComplete: "شاباش! گیم مکمل ہو گئی!",
  earnedPoints: "حاصل پوائنٹس",
  playAgain: "دوبارہ کھیلیں",
  historyTab: "سابقہ ریکارڈ",
  activitiesTab: "تمام گیمز",
  verifiedTextbookBadge: "تصدیق شدہ نصابی مواد",
  generalBrainGameBadge: "جنرل برین گیم",
  noHistory: "ابھی تک کوئی فن زون گیم نہیں کھیلی گئی۔ اوپر سے کوئی گیم منتخب کریں!",
};

const ROMAN_URDU_STRINGS: FunZoneUiStrings = {
  ...EN_STRINGS,
  brandTitle: "SmartStudy FunZone",
  heroGreeting: (name) => `Khel khel mein seekhne ke liye ready hain, ${name}?`,
  heroSub:
    "Zuno ke sath 8 interactive games, puzzles, diagrams aur virtual science lab experiments.",
  continuePlaying: "Adhoori Game Jaari Rakhein",
  recommendedByZuno: "Zuno Ki Sifarish",
  dailyFeatured: "Aaj Ka Special Challenge",
  playNow: "Abhi Khelein",
  resume: "Jaari Rakhein",
  backToFunzone: "FunZone Par Wapis",
  hint: "Zuno Hint",
  finish: "Result Dekhein",
  startGame: "Game Shuru Karein",
  sessionComplete: "Shabash! Game Complete Ho Gayi!",
  playAgain: "Dobara Khelein",
};

export function getFunZoneUiStrings(uiLang: FunZoneInterfaceLanguage): FunZoneUiStrings {
  if (uiLang === "urdu") return UR_STRINGS;
  if (uiLang === "roman_urdu") return ROMAN_URDU_STRINGS;
  return EN_STRINGS;
}

export function formatSeconds(sec: number): string {
  const safe = Math.max(0, Math.floor(sec));
  const m = Math.floor(safe / 60);
  const s = safe % 60;
  return `${m}:${s < 10 ? "0" : ""}${s}`;
}
