"use client";

import type {
  AcademicClass,
  AcademicSession,
  EducationBoard,
  PreferredLanguage,
  StudyMedium,
  Subject,
} from "@smartstudy/shared-types";
import { AnimatePresence, motion } from "framer-motion";
import {
  ArrowLeft,
  ArrowRight,
  BookOpen,
  Building2,
  Calendar,
  Check,
  CheckCircle2,
  Clock,
  GraduationCap,
  Languages,
  Loader2,
  Sparkles,
  Target,
} from "lucide-react";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useMemo, useState } from "react";

import { Logo } from "@/components/brand/logo";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Spinner } from "@/components/ui/spinner";
import { academicsApi, getApiErrorMessage, studentsApi } from "@/lib/api-client";
import { formatDateReadable, formatLanguage, formatMedium, formatStudyDuration } from "@/lib/utils";
import { useAuthStore } from "@/store/auth-store";

const TOTAL_STEPS = 8;

const STEP_META = [
  { title: "Select Your Class", subtitle: "Which class are you studying in right now?", icon: GraduationCap },
  { title: "Select Education Board", subtitle: "Choose your Punjab BISE examination board.", icon: Building2 },
  { title: "Select Academic Session", subtitle: "Pick your current academic year.", icon: Calendar },
  { title: "Select Study Medium", subtitle: "Are your textbooks in English or Urdu medium?", icon: BookOpen },
  { title: "Preferred Explanation Language", subtitle: "How would you like concepts explained to you?", icon: Languages },
  { title: "Select Your Subjects", subtitle: "Choose all subjects you are preparing for.", icon: Sparkles },
  { title: "Set Your Study Goals", subtitle: "Tell us your daily routine and exam targets.", icon: Target },
  { title: "Confirm Your Profile", subtitle: "Review your choices before launching your dashboard.", icon: CheckCircle2 },
] as const;

const DAILY_TIME_PRESETS = [
  { label: "30 mins", minutes: 30, hint: "Light daily review" },
  { label: "1 hour", minutes: 60, hint: "Steady routine" },
  { label: "1.5 hours", minutes: 90, hint: "Recommended" },
  { label: "2 hours", minutes: 120, hint: "Focused exam prep" },
  { label: "3 hours", minutes: 180, hint: "Intensive prep" },
];

export function OnboardingWizard() {
  const router = useRouter();
  const user = useAuthStore((s) => s.user);
  const setUser = useAuthStore((s) => s.setUser);
  const logout = useAuthStore((s) => s.logout);

  const [step, setStep] = useState(1);
  const [loadingInit, setLoadingInit] = useState(true);
  const [initError, setInitError] = useState<string | null>(null);

  // Academic catalog from backend
  const [classes, setClasses] = useState<AcademicClass[]>([]);
  const [boards, setBoards] = useState<EducationBoard[]>([]);
  const [sessions, setSessions] = useState<AcademicSession[]>([]);
  const [subjects, setSubjects] = useState<Subject[]>([]);
  const [loadingSubjects, setLoadingSubjects] = useState(false);

  // Form selections
  const [classId, setClassId] = useState<string>("");
  const [boardId, setBoardId] = useState<string>("");
  const [sessionId, setSessionId] = useState<string>("");
  const [medium, setMedium] = useState<StudyMedium>("english");
  const [preferredLanguage, setPreferredLanguage] = useState<PreferredLanguage>("roman_urdu");
  const [selectedSubjectIds, setSelectedSubjectIds] = useState<string[]>([]);
  const [dailyStudyMinutes, setDailyStudyMinutes] = useState<number>(90);
  const [targetMarks, setTargetMarks] = useState<string>("");
  const [examDate, setExamDate] = useState<string>("");

  const [stepError, setStepError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const loadCatalog = useCallback(async () => {
    setLoadingInit(true);
    setInitError(null);
    try {
      const [classesData, boardsData, sessionsData] = await Promise.all([
        academicsApi.getClasses(),
        academicsApi.getBoards(),
        academicsApi.getSessions(),
      ]);
      const matricClasses = classesData.filter(
        (c) => c.grade_number === 9 || c.grade_number === 10
      );
      setClasses(matricClasses.length > 0 ? matricClasses : classesData);
      setBoards(boardsData);
      setSessions(sessionsData);
      if (sessionsData.length > 0) {
        setSessionId((prev) => prev || sessionsData[0].id);
      }
    } catch (err) {
      setInitError(getApiErrorMessage(err, "Unable to load academic configuration."));
    } finally {
      setLoadingInit(false);
    }
  }, []);

  useEffect(() => {
    void loadCatalog();
  }, [loadCatalog]);

  // Dynamically load subjects whenever class or board changes
  useEffect(() => {
    if (!classId) {
      setSubjects([]);
      return;
    }
    let cancelled = false;
    setLoadingSubjects(true);
    setStepError(null);

    academicsApi
      .getSubjects({ class_id: classId, board_id: boardId || undefined })
      .then((data) => {
        if (!cancelled) {
          setSubjects(data);
          // Retain only still-valid subject selections
          const validIds = new Set(data.map((s) => s.id));
          setSelectedSubjectIds((prev) => prev.filter((id) => validIds.has(id)));
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setStepError(getApiErrorMessage(err, "Failed to load subjects for your selection."));
        }
      })
      .finally(() => {
        if (!cancelled) setLoadingSubjects(false);
      });

    return () => {
      cancelled = true;
    };
  }, [classId, boardId]);

  const selectedClass = useMemo(() => classes.find((c) => c.id === classId), [classes, classId]);
  const selectedBoard = useMemo(() => boards.find((b) => b.id === boardId), [boards, boardId]);
  const selectedSession = useMemo(
    () => sessions.find((s) => s.id === sessionId),
    [sessions, sessionId]
  );
  const selectedSubjects = useMemo(
    () => subjects.filter((s) => selectedSubjectIds.includes(s.id)),
    [subjects, selectedSubjectIds]
  );

  const toggleSubject = (id: string) => {
    setSelectedSubjectIds((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
  };

  const validateCurrentStep = (): boolean => {
    setStepError(null);
    if (step === 1 && !classId) {
      setStepError("Please choose your class to continue.");
      return false;
    }
    if (step === 2 && !boardId) {
      setStepError("Please select your Punjab education board.");
      return false;
    }
    if (step === 3 && !sessionId) {
      setStepError("Please select an academic session.");
      return false;
    }
    if (step === 6 && selectedSubjectIds.length === 0) {
      setStepError("Please select at least one subject to build your dashboard.");
      return false;
    }
    if (step === 7) {
      if (dailyStudyMinutes < 15 || dailyStudyMinutes > 720) {
        setStepError("Daily study time should be between 15 and 720 minutes.");
        return false;
      }
      if (targetMarks.trim()) {
        const parsed = Number(targetMarks);
        if (!Number.isInteger(parsed) || parsed < 1 || parsed > 1200) {
          setStepError("Target marks should be a whole number between 1 and 1200.");
          return false;
        }
      }
    }
    return true;
  };

  const handleNext = () => {
    if (!validateCurrentStep()) return;
    setStep((prev) => Math.min(prev + 1, TOTAL_STEPS));
  };

  const handleBack = () => {
    setStepError(null);
    setStep((prev) => Math.max(prev - 1, 1));
  };

  const handleSubmit = async () => {
    setStepError(null);
    setSubmitting(true);
    try {
      await studentsApi.completeOnboarding({
        class_id: classId,
        board_id: boardId,
        academic_session_id: sessionId,
        medium,
        preferred_language: preferredLanguage,
        subject_ids: selectedSubjectIds,
        daily_study_minutes: dailyStudyMinutes,
        target_marks: targetMarks.trim() ? Number(targetMarks) : null,
        exam_date: examDate.trim() ? examDate : null,
      });

      if (user) {
        setUser({ ...user, onboarding_completed: true });
      }
      router.replace("/dashboard");
    } catch (err) {
      setStepError(getApiErrorMessage(err, "Could not save your onboarding profile."));
    } finally {
      setSubmitting(false);
    }
  };

  const currentMeta = STEP_META[step - 1];
  const StepIcon = currentMeta.icon;
  const progressPercent = Math.round((step / TOTAL_STEPS) * 100);

  if (loadingInit) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-brand-cream">
        <Spinner label="Preparing your academic options..." />
      </div>
    );
  }

  if (initError) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-brand-cream px-4">
        <Card className="w-full max-w-md">
          <CardContent className="space-y-4 p-6 text-center">
            <Alert variant="error">{initError}</Alert>
            <Button onClick={() => void loadCatalog()}>Try Again</Button>
          </CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-brand-cream px-4 py-6 sm:px-6 lg:px-8">
      <div className="mx-auto max-w-3xl space-y-6">
        {/* Top bar */}
        <header className="flex items-center justify-between">
          <Logo href="/" size="sm" />
          <div className="flex items-center gap-3">
            <Badge variant="blue">
              Step {step} of {TOTAL_STEPS}
            </Badge>
            <Button
              variant="ghost"
              size="sm"
              onClick={async () => {
                await logout();
                router.replace("/login");
              }}
            >
              Sign Out
            </Button>
          </div>
        </header>

        {/* Progress bar */}
        <div className="space-y-2">
          <div className="h-2.5 w-full overflow-hidden rounded-full bg-brand-cream-dark">
            <div
              className="h-full rounded-full bg-brand-blue transition-all duration-300"
              style={{ width: `${progressPercent}%` }}
            />
          </div>
          <div className="flex justify-between text-xs font-semibold text-brand-muted">
            <span>Academic Setup</span>
            <span>{progressPercent}% complete</span>
          </div>
        </div>

        {/* Main Card */}
        <Card className="overflow-hidden shadow-soft">
          <CardContent className="p-6 sm:p-8">
            <div className="mb-6 flex items-start gap-4">
              <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-brand-blue-soft text-brand-blue">
                <StepIcon className="h-6 w-6" />
              </div>
              <div>
                <h1 className="text-2xl font-extrabold text-brand-ink">{currentMeta.title}</h1>
                <p className="mt-1 text-sm text-brand-muted">{currentMeta.subtitle}</p>
              </div>
            </div>

            {stepError ? (
              <Alert variant="error" className="mb-5">
                {stepError}
              </Alert>
            ) : null}

            <AnimatePresence mode="wait">
              <motion.div
                key={step}
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -8 }}
                transition={{ duration: 0.18 }}
              >
                {/* STEP 1: Select Class */}
                {step === 1 ? (
                  <div className="grid gap-4 sm:grid-cols-3">
                    {classes.map((cls) => {
                      const active = classId === cls.id;
                      return (
                        <button
                          key={cls.id}
                          type="button"
                          onClick={() => setClassId(cls.id)}
                          className={`group rounded-2xl border-2 p-5 text-left transition-all ${
                            active
                              ? "border-brand-blue bg-brand-blue-soft/60 shadow-sm"
                              : "border-brand-cream-dark bg-white hover:border-brand-blue/50"
                          }`}
                        >
                          <div className="flex items-center justify-between">
                            <span
                              className={`flex h-10 w-10 items-center justify-center rounded-xl text-lg font-extrabold ${
                                active
                                  ? "bg-brand-blue text-white"
                                  : "bg-brand-cream text-brand-ink"
                              }`}
                            >
                              {cls.grade_number}
                            </span>
                            {active ? <Check className="h-5 w-5 text-brand-blue" /> : null}
                          </div>
                          <p className="mt-4 text-lg font-bold text-brand-ink">{cls.name}</p>
                          <p className="mt-1 text-xs text-brand-muted">
                            {cls.grade_number === 9 ? "Matric Part I (SSC-I)" : "Matric Part II (SSC-II)"}
                          </p>
                        </button>
                      );
                    })}
                  </div>
                ) : null}

                {/* STEP 2: Select Education Board */}
                {step === 2 ? (
                  <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                    {boards.map((board) => {
                      const active = boardId === board.id;
                      return (
                        <button
                          key={board.id}
                          type="button"
                          onClick={() => setBoardId(board.id)}
                          className={`flex items-center justify-between rounded-2xl border-2 p-4 text-left transition-all ${
                            active
                              ? "border-brand-blue bg-brand-blue-soft/60"
                              : "border-brand-cream-dark bg-white hover:border-brand-blue/50"
                          }`}
                        >
                          <div>
                            <p className="font-bold text-brand-ink">{board.name}</p>
                            <p className="text-xs text-brand-muted">{board.authority_type}</p>
                          </div>
                          {active ? (
                            <CheckCircle2 className="h-5 w-5 shrink-0 text-brand-blue" />
                          ) : null}
                        </button>
                      );
                    })}
                  </div>
                ) : null}

                {/* STEP 3: Select Academic Session */}
                {step === 3 ? (
                  <div className="grid gap-4 sm:grid-cols-2">
                    {sessions.map((sess) => {
                      const active = sessionId === sess.id;
                      return (
                        <button
                          key={sess.id}
                          type="button"
                          onClick={() => setSessionId(sess.id)}
                          className={`rounded-2xl border-2 p-5 text-left transition-all ${
                            active
                              ? "border-brand-blue bg-brand-blue-soft/60"
                              : "border-brand-cream-dark bg-white hover:border-brand-blue/50"
                          }`}
                        >
                          <div className="flex items-center justify-between">
                            <p className="text-lg font-extrabold text-brand-ink">{sess.name}</p>
                            {active ? <CheckCircle2 className="h-5 w-5 text-brand-blue" /> : null}
                          </div>
                          <p className="mt-1 text-xs text-brand-muted">
                            {sess.start_date && sess.end_date
                              ? `${formatDateReadable(sess.start_date)} — ${formatDateReadable(sess.end_date)}`
                              : "Active Academic Session"}
                          </p>
                        </button>
                      );
                    })}
                  </div>
                ) : null}

                {/* STEP 4: Select Medium */}
                {step === 4 ? (
                  <div className="grid gap-4 sm:grid-cols-2">
                    <button
                      type="button"
                      onClick={() => setMedium("english")}
                      className={`rounded-2xl border-2 p-6 text-left transition-all ${
                        medium === "english"
                          ? "border-brand-blue bg-brand-blue-soft/60"
                          : "border-brand-cream-dark bg-white hover:border-brand-blue/50"
                      }`}
                    >
                      <div className="flex items-center justify-between">
                        <Badge variant="blue">English</Badge>
                        {medium === "english" ? (
                          <CheckCircle2 className="h-5 w-5 text-brand-blue" />
                        ) : null}
                      </div>
                      <p className="mt-3 text-xl font-extrabold text-brand-ink">English Medium</p>
                      <p className="mt-1 text-sm text-brand-muted">
                        Science, Mathematics, and textbooks written in English.
                      </p>
                    </button>

                    <button
                      type="button"
                      onClick={() => setMedium("urdu")}
                      className={`rounded-2xl border-2 p-6 text-left transition-all ${
                        medium === "urdu"
                          ? "border-brand-blue bg-brand-blue-soft/60"
                          : "border-brand-cream-dark bg-white hover:border-brand-blue/50"
                      }`}
                    >
                      <div className="flex items-center justify-between">
                        <Badge variant="green">اردو</Badge>
                        {medium === "urdu" ? (
                          <CheckCircle2 className="h-5 w-5 text-brand-blue" />
                        ) : null}
                      </div>
                      <p className="mt-3 text-xl font-extrabold text-brand-ink">Urdu Medium</p>
                      <p dir="rtl" className="urdu-text mt-1 text-right text-sm text-brand-muted">
                        اردو میڈیم نصابی کتب اور امتحانی تیاری کے لیے۔
                      </p>
                    </button>
                  </div>
                ) : null}

                {/* STEP 5: Preferred Explanation Language */}
                {step === 5 ? (
                  <div className="grid gap-4">
                    {(
                      [
                        {
                          value: "english" as const,
                          title: "English",
                          desc: "Clear, student-friendly explanations in standard English.",
                          sample: "Photosynthesis is how plants turn sunlight into food.",
                          rtl: false,
                        },
                        {
                          value: "roman_urdu" as const,
                          title: "Roman Urdu",
                          desc: "Easy everyday Urdu written in English letters — great for quick understanding.",
                          sample: "Photosynthesis wo amal hai jis mein poday sooraj ki roshni se khurak banate hain.",
                          rtl: false,
                        },
                        {
                          value: "urdu" as const,
                          title: "Urdu (اردو)",
                          desc: "Complete Urdu script explanations with right-to-left readability.",
                          sample: "ضیائی تالیف وہ عمل ہے جس کے ذریعے پودے سورج کی روشنی سے خوراک تیار کرتے ہیں۔",
                          rtl: true,
                        },
                      ] as const
                    ).map((opt) => {
                      const active = preferredLanguage === opt.value;
                      return (
                        <button
                          key={opt.value}
                          type="button"
                          onClick={() => setPreferredLanguage(opt.value)}
                          className={`rounded-2xl border-2 p-5 text-left transition-all ${
                            active
                              ? "border-brand-blue bg-brand-blue-soft/60"
                              : "border-brand-cream-dark bg-white hover:border-brand-blue/50"
                          }`}
                        >
                          <div className="flex items-center justify-between">
                            <p className="text-lg font-bold text-brand-ink">{opt.title}</p>
                            {active ? <CheckCircle2 className="h-5 w-5 text-brand-blue" /> : null}
                          </div>
                          <p className="mt-1 text-sm text-brand-muted">{opt.desc}</p>
                          <p
                            dir={opt.rtl ? "rtl" : "ltr"}
                            className={`mt-3 rounded-xl bg-brand-cream/80 px-3.5 py-2 text-xs font-medium text-brand-ink ${
                              opt.rtl ? "urdu-text text-right text-sm" : ""
                            }`}
                          >
                            {opt.sample}
                          </p>
                        </button>
                      );
                    })}
                  </div>
                ) : null}

                {/* STEP 6: Select Subjects */}
                {step === 6 ? (
                  <div className="space-y-4">
                    <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl bg-brand-cream/70 px-4 py-3 text-sm">
                      <span className="font-semibold text-brand-ink">
                        Subjects for {selectedClass?.name} ({selectedBoard?.name})
                      </span>
                      <div className="flex items-center gap-3">
                        <span className="text-xs font-bold text-brand-blue">
                          {selectedSubjectIds.length} selected
                        </span>
                        <button
                          type="button"
                          className="text-xs font-semibold text-brand-muted underline hover:text-brand-blue"
                          onClick={() =>
                            setSelectedSubjectIds(
                              selectedSubjectIds.length === subjects.length
                                ? []
                                : subjects.map((s) => s.id)
                            )
                          }
                        >
                          {selectedSubjectIds.length === subjects.length ? "Clear all" : "Select all"}
                        </button>
                      </div>
                    </div>

                    {loadingSubjects ? (
                      <div className="py-10">
                        <Spinner label="Loading subjects..." />
                      </div>
                    ) : subjects.length === 0 ? (
                      <Alert variant="info">
                        No active subjects were found for this class and board yet.
                      </Alert>
                    ) : (
                      <div className="grid gap-3 sm:grid-cols-2">
                        {subjects.map((subj) => {
                          const checked = selectedSubjectIds.includes(subj.id);
                          return (
                            <button
                              key={subj.id}
                              type="button"
                              onClick={() => toggleSubject(subj.id)}
                              className={`flex items-center justify-between rounded-2xl border-2 p-4 text-left transition-all ${
                                checked
                                  ? "border-brand-green bg-brand-green-soft/70"
                                  : "border-brand-cream-dark bg-white hover:border-brand-green/60"
                              }`}
                            >
                              <div>
                                <p className="font-bold text-brand-ink">{subj.name}</p>
                                {subj.code ? (
                                  <p className="text-xs font-medium text-brand-muted">{subj.code}</p>
                                ) : null}
                              </div>
                              <span
                                className={`flex h-6 w-6 items-center justify-center rounded-lg border-2 ${
                                  checked
                                    ? "border-brand-green bg-brand-green text-white"
                                    : "border-brand-cream-dark bg-white"
                                }`}
                              >
                                {checked ? <Check className="h-4 w-4" /> : null}
                              </span>
                            </button>
                          );
                        })}
                      </div>
                    )}
                  </div>
                ) : null}

                {/* STEP 7: Study Goals */}
                {step === 7 ? (
                  <div className="space-y-6">
                    <div className="space-y-3">
                      <Label className="flex items-center gap-2">
                        <Clock className="h-4 w-4 text-brand-blue" />
                        Daily Available Study Time
                      </Label>
                      <div className="grid gap-2.5 sm:grid-cols-5">
                        {DAILY_TIME_PRESETS.map((preset) => {
                          const active = dailyStudyMinutes === preset.minutes;
                          return (
                            <button
                              key={preset.minutes}
                              type="button"
                              onClick={() => setDailyStudyMinutes(preset.minutes)}
                              className={`rounded-xl border-2 p-3 text-center transition-all ${
                                active
                                  ? "border-brand-blue bg-brand-blue-soft/70"
                                  : "border-brand-cream-dark bg-white hover:border-brand-blue/40"
                              }`}
                            >
                              <p className="text-sm font-extrabold text-brand-ink">{preset.label}</p>
                              <p className="mt-0.5 text-[11px] text-brand-muted">{preset.hint}</p>
                            </button>
                          );
                        })}
                      </div>
                      <div className="flex items-center gap-3 pt-1">
                        <Label htmlFor="daily_minutes" className="text-xs text-brand-muted">
                          Or enter custom minutes:
                        </Label>
                        <Input
                          id="daily_minutes"
                          type="number"
                          min={15}
                          max={720}
                          value={dailyStudyMinutes}
                          onChange={(e) => setDailyStudyMinutes(Number(e.target.value) || 0)}
                          className="w-28"
                        />
                        <span className="text-xs font-semibold text-brand-blue">
                          ({formatStudyDuration(dailyStudyMinutes)})
                        </span>
                      </div>
                    </div>

                    <div className="grid gap-4 sm:grid-cols-2">
                      <div className="space-y-1.5">
                        <Label htmlFor="target_marks">Target Marks (Optional)</Label>
                        <Input
                          id="target_marks"
                          type="number"
                          min={1}
                          max={1200}
                          placeholder="e.g., 510 (out of 555) or 1020"
                          value={targetMarks}
                          onChange={(e) => setTargetMarks(e.target.value)}
                        />
                        <p className="text-xs text-brand-muted">
                          Set a goal score to keep yourself motivated.
                        </p>
                      </div>

                      <div className="space-y-1.5">
                        <Label htmlFor="exam_date">Upcoming Exam Date (Optional)</Label>
                        <Input
                          id="exam_date"
                          type="date"
                          value={examDate}
                          onChange={(e) => setExamDate(e.target.value)}
                        />
                        <p className="text-xs text-brand-muted">
                          If configured, your dashboard shows a live exam countdown.
                        </p>
                      </div>
                    </div>
                  </div>
                ) : null}

                {/* STEP 8: Confirmation */}
                {step === 8 ? (
                  <div className="space-y-5">
                    <div className="grid gap-3 sm:grid-cols-2">
                      {[
                        { label: "Class", value: selectedClass?.name ?? "-", editStep: 1 },
                        { label: "Education Board", value: selectedBoard?.name ?? "-", editStep: 2 },
                        { label: "Academic Session", value: selectedSession?.name ?? "-", editStep: 3 },
                        { label: "Study Medium", value: formatMedium(medium), editStep: 4 },
                        {
                          label: "Explanation Language",
                          value: formatLanguage(preferredLanguage),
                          editStep: 5,
                        },
                        {
                          label: "Daily Study Goal",
                          value: formatStudyDuration(dailyStudyMinutes),
                          editStep: 7,
                        },
                        {
                          label: "Target Marks",
                          value: targetMarks.trim() ? `${targetMarks} marks` : "Not set",
                          editStep: 7,
                        },
                        {
                          label: "Examination Date",
                          value: examDate ? formatDateReadable(examDate) : "Not set",
                          editStep: 7,
                        },
                      ].map((row) => (
                        <div
                          key={row.label}
                          className="flex items-start justify-between rounded-2xl border border-brand-cream-dark bg-brand-cream/40 p-4"
                        >
                          <div>
                            <p className="text-xs font-semibold uppercase tracking-wider text-brand-muted">
                              {row.label}
                            </p>
                            <p className="mt-1 font-bold text-brand-ink">{row.value}</p>
                          </div>
                          <button
                            type="button"
                            onClick={() => setStep(row.editStep)}
                            className="text-xs font-bold text-brand-blue hover:underline"
                          >
                            Edit
                          </button>
                        </div>
                      ))}
                    </div>

                    <div className="rounded-2xl border border-brand-cream-dark bg-brand-cream/40 p-4">
                      <div className="flex items-center justify-between">
                        <p className="text-xs font-semibold uppercase tracking-wider text-brand-muted">
                          Selected Subjects ({selectedSubjects.length})
                        </p>
                        <button
                          type="button"
                          onClick={() => setStep(6)}
                          className="text-xs font-bold text-brand-blue hover:underline"
                        >
                          Edit Subjects
                        </button>
                      </div>
                      <div className="mt-3 flex flex-wrap gap-2">
                        {selectedSubjects.map((s) => (
                          <Badge key={s.id} variant="green">
                            {s.name}
                          </Badge>
                        ))}
                      </div>
                    </div>
                  </div>
                ) : null}
              </motion.div>
            </AnimatePresence>

            {/* Footer Controls */}
            <div className="mt-8 flex items-center justify-between border-t border-brand-cream-dark pt-5">
              <Button
                type="button"
                variant="outline"
                onClick={handleBack}
                disabled={step === 1 || submitting}
              >
                <ArrowLeft className="h-4 w-4" />
                Back
              </Button>

              {step < TOTAL_STEPS ? (
                <Button type="button" variant="primary" onClick={handleNext}>
                  Continue
                  <ArrowRight className="h-4 w-4" />
                </Button>
              ) : (
                <Button
                  type="button"
                  variant="coral"
                  size="lg"
                  onClick={handleSubmit}
                  disabled={submitting}
                >
                  {submitting ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" />
                      Saving your profile...
                    </>
                  ) : (
                    <>
                      Complete Setup &amp; Open Dashboard
                      <ArrowRight className="h-4 w-4" />
                    </>
                  )}
                </Button>
              )}
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
