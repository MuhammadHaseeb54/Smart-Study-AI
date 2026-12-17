"use client";

import { BarChart3, CheckCircle2, Globe, Plus, ShieldCheck, Trash2 } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Spinner } from "@/components/ui/spinner";
import { getApiErrorMessage } from "@/lib/api-client";
import {
  funzoneApi,
  type AdminFunZoneAnalytics,
  type AdminFunZonePack,
  type FunZoneDifficulty,
} from "@/lib/funzone-api";

const STARTER_CONTENT_BY_SLUG: Record<string, string> = {
  memory_match: JSON.stringify(
    {
      match_type: "term_and_definition",
      pairs: [
        {
          id: "p1",
          left_en: "Force",
          right_en: "F = ma",
          left_ur: "قوت",
          right_ur: "F = ma",
          hint_en: "Newton's 2nd Law",
          hint_ur: "نیوٹن کا دوسرا قانون",
          explanation_en: "Force equals mass times acceleration.",
          explanation_ur: "قوت کمیت اور اسراع کے حاصل ضرب کے برابر ہے۔",
        },
      ],
    },
    null,
    2
  ),
  puzzle_master: JSON.stringify(
    {
      puzzles: [
        {
          id: "pz1",
          puzzle_type: "number_sequence",
          prompt_en: "Find the next number: 2, 4, 8, 16, ?",
          prompt_ur: "اگلا عدد معلوم کریں: 2, 4, 8, 16, ?",
          visual_tokens: ["2", "4", "8", "16", "?"],
          input_mode: "mcq",
          options_en: ["24", "32", "30", "36"],
          options_ur: ["24", "32", "30", "36"],
          correct_answer: "32",
          hint_en: "Each number doubles.",
          hint_ur: "ہر عدد دگنا ہو رہا ہے۔",
          explanation_en: "16 × 2 = 32.",
          explanation_ur: "16 × 2 = 32۔",
        },
      ],
    },
    null,
    2
  ),
  word_hunt: JSON.stringify(
    {
      words_en: [{ word: "ATOM", clue: "Smallest particle of an element." }],
      words_ur: [{ word: "ایٹم", clue: "کسی عنصر کا سب سے چھوٹا ذرہ۔" }],
    },
    null,
    2
  ),
  label_diagram: JSON.stringify(
    {
      diagram_key: "plant_cell",
      markers: [
        {
          id: "m1",
          number: 1,
          x: 28,
          y: 44,
          label_en: "Nucleus",
          label_ur: "نیوکلیس",
          explanation_en: "Control center of the cell.",
          explanation_ur: "خلیے کا کنٹرول سینٹر۔",
        },
      ],
    },
    null,
    2
  ),
  treasure_hunt: JSON.stringify(
    {
      mission_theme: "island_expedition",
      treasure_title_en: "Scholar's Gold",
      treasure_title_ur: "علم کا خزانہ",
      stages: [
        {
          stage_number: 1,
          id: "s1",
          stage_type: "clue_mcq",
          location_en: "Gate 1",
          location_ur: "دروازہ 1",
          prompt_en: "SI unit of force?",
          prompt_ur: "قوت کی SI اکائی؟",
          options_en: ["Newton", "Joule", "Watt", "Volt"],
          options_ur: ["نیوٹن", "جول", "واٹ", "وولٹ"],
          correct_answer: "Newton",
          correct_answer_ur: "نیوٹن",
          hint_en: "Symbol is N.",
          hint_ur: "علامت N ہے۔",
          explanation_en: "Force is measured in Newtons.",
          explanation_ur: "قوت کی اکائی نیوٹن ہے۔",
        },
      ],
    },
    null,
    2
  ),
  science_lab: JSON.stringify(
    {
      experiment_key: "circuit_builder",
      objectives_en: ["Observe Ohm's Law I = V/R."],
      objectives_ur: ["اوہم کے قانون I = V/R کا مشاہدہ کریں۔"],
      assessment: {
        prompt_en: "If V=6V and R=3Ω, what is I?",
        prompt_ur: "اگر V=6V اور R=3Ω ہو تو کرنٹ کیا ہوگا؟",
        options_en: ["1 A", "2 A", "3 A", "18 A"],
        options_ur: ["1 A", "2 A", "3 A", "18 A"],
        correct_answer: "2 A",
        hint_en: "I = V / R.",
        hint_ur: "I = V / R۔",
        explanation_en: "6 / 3 = 2 A.",
        explanation_ur: "6 / 3 = 2 A۔",
      },
    },
    null,
    2
  ),
};

export function FunZoneAdminPanel() {
  const [packs, setPacks] = useState<AdminFunZonePack[]>([]);
  const [analytics, setAnalytics] = useState<AdminFunZoneAnalytics | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [showCreate, setShowCreate] = useState(false);

  const [activitySlug, setActivitySlug] = useState("memory_match");
  const [code, setCode] = useState("");
  const [titleEn, setTitleEn] = useState("");
  const [titleUr, setTitleUr] = useState("");
  const [difficulty, setDifficulty] = useState<FunZoneDifficulty>("medium");
  const [isGeneral, setIsGeneral] = useState(false);
  const [sourceRef, setSourceRef] = useState("");
  const [contentJson, setContentJson] = useState(STARTER_CONTENT_BY_SLUG.memory_match);

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [p, a] = await Promise.all([
        funzoneApi.listAdminPacks(),
        funzoneApi.getAdminAnalytics(),
      ]);
      setPacks(p);
      setAnalytics(a);
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to load FunZone packs."));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const handleCreate = async () => {
    setError(null);
    setSuccess(null);
    if (!code.trim() || !titleEn.trim() || !titleUr.trim()) {
      setError("Provide pack code, English title, and Urdu title.");
      return;
    }
    let parsed: Record<string, unknown>;
    try {
      parsed = JSON.parse(contentJson);
    } catch {
      setError("Content JSON is invalid. Fix JSON syntax before saving.");
      return;
    }
    try {
      await funzoneApi.createAdminPack({
        activity_slug: activitySlug,
        code: code.trim(),
        title_en: titleEn.trim(),
        title_ur: titleUr.trim(),
        difficulty,
        is_general_brain_game: isGeneral,
        source_reference: sourceRef.trim() || null,
        content: parsed,
        verification_status: "draft",
        is_published: false,
      });
      setCode("");
      setTitleEn("");
      setTitleUr("");
      setSourceRef("");
      setShowCreate(false);
      setSuccess("FunZone pack saved as Draft. Verify it before publishing to students.");
      await loadAll();
    } catch (err) {
      setError(getApiErrorMessage(err, "Failed to create FunZone pack."));
    }
  };

  const handleVerify = async (pack: AdminFunZonePack) => {
    setError(null);
    try {
      await funzoneApi.updateAdminPack(pack.id, { verification_status: "verified" });
      setSuccess(`Verified "${pack.title_en}". You can now publish it.`);
      await loadAll();
    } catch (err) {
      setError(getApiErrorMessage(err, "Verification failed."));
    }
  };

  const handleTogglePublish = async (pack: AdminFunZonePack) => {
    setError(null);
    try {
      await funzoneApi.updateAdminPack(pack.id, { is_published: !pack.is_published });
      setSuccess(
        pack.is_published
          ? `Unpublished "${pack.title_en}".`
          : `Published "${pack.title_en}" to students.`
      );
      await loadAll();
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to change publish state."));
    }
  };

  const handleDelete = async (pack: AdminFunZonePack) => {
    if (!window.confirm(`Delete pack "${pack.title_en}" permanently?`)) return;
    try {
      await funzoneApi.deleteAdminPack(pack.id);
      await loadAll();
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to delete pack."));
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-extrabold text-brand-ink">
            FunZone Bilingual Content Studio &amp; Verification
          </h2>
          <p className="text-xs text-brand-muted">
            Author, verify, and publish textbook-linked bilingual (English &amp; Urdu) FunZone packs.
            Students only receive verified &amp; published content.
          </p>
        </div>
        <Button onClick={() => setShowCreate((s) => !s)}>
          <Plus className="h-4 w-4" />
          {showCreate ? "Close Form" : "New FunZone Pack"}
        </Button>
      </div>

      {error ? <Alert variant="error">{error}</Alert> : null}
      {success ? <Alert variant="success">{success}</Alert> : null}

      {/* Live FunZone Analytics */}
      {analytics ? (
        <div className="grid gap-3 sm:grid-cols-4">
          <Card>
            <CardContent className="p-4">
              <p className="text-xs font-bold uppercase text-brand-muted">Verified &amp; Live Packs</p>
              <p className="mt-1 text-2xl font-extrabold text-brand-blue">
                {analytics.verified_published_packs} / {analytics.total_packs}
              </p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4">
              <p className="text-xs font-bold uppercase text-brand-muted">Total Sessions</p>
              <p className="mt-1 text-2xl font-extrabold text-brand-ink">
                {analytics.total_sessions}
              </p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4">
              <p className="text-xs font-bold uppercase text-brand-muted">Completed Sessions</p>
              <p className="mt-1 text-2xl font-extrabold text-brand-green-dark">
                {analytics.completed_sessions}
              </p>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-4">
              <p className="flex items-center gap-1 text-xs font-bold uppercase text-brand-muted">
                <BarChart3 className="h-3.5 w-3.5" /> Avg Accuracy
              </p>
              <p className="mt-1 text-2xl font-extrabold text-brand-coral">
                {analytics.average_accuracy}%
              </p>
            </CardContent>
          </Card>
        </div>
      ) : null}

      {showCreate ? (
        <Card className="border-brand-blue/30">
          <CardHeader>
            <CardTitle className="text-base">Create Bilingual FunZone Content Pack (Draft)</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            <div className="grid gap-3 sm:grid-cols-3">
              <select
                value={activitySlug}
                onChange={(e) => {
                  setActivitySlug(e.target.value);
                  setContentJson(STARTER_CONTENT_BY_SLUG[e.target.value] ?? "{}");
                }}
                className="rounded-xl border border-brand-cream-dark bg-white px-3 py-2 text-sm"
              >
                <option value="memory_match">Memory Match</option>
                <option value="puzzle_master">Puzzle Master</option>
                <option value="word_hunt">Word Hunt</option>
                <option value="label_diagram">Label the Diagram</option>
                <option value="treasure_hunt">Knowledge Treasure Hunt</option>
                <option value="science_lab">Virtual Science Lab</option>
              </select>
              <Input
                value={code}
                onChange={(e) => setCode(e.target.value)}
                placeholder="Unique pack code (e.g. mm_bio_ch4)"
              />
              <select
                value={difficulty}
                onChange={(e) => setDifficulty(e.target.value as FunZoneDifficulty)}
                className="rounded-xl border border-brand-cream-dark bg-white px-3 py-2 text-sm"
              >
                <option value="easy">Easy</option>
                <option value="medium">Medium</option>
                <option value="hard">Hard</option>
              </select>
            </div>

            <div className="grid gap-3 sm:grid-cols-2">
              <Input
                value={titleEn}
                onChange={(e) => setTitleEn(e.target.value)}
                placeholder="English Pack Title"
              />
              <Input
                dir="rtl"
                value={titleUr}
                onChange={(e) => setTitleUr(e.target.value)}
                placeholder="اردو عنوان"
                className="urdu-text"
              />
            </div>

            <div className="grid gap-3 sm:grid-cols-2">
              <Input
                value={sourceRef}
                onChange={(e) => setSourceRef(e.target.value)}
                placeholder="Textbook Source Reference (e.g. PTB Biology Class 9 Ch 4)"
              />
              <label className="flex items-center gap-2 text-xs font-bold text-brand-ink">
                <input
                  type="checkbox"
                  checked={isGeneral}
                  onChange={(e) => setIsGeneral(e.target.checked)}
                />
                General Brain Game (Not bound to a specific textbook chapter)
              </label>
            </div>

            <textarea
              rows={8}
              value={contentJson}
              onChange={(e) => setContentJson(e.target.value)}
              className="w-full rounded-xl border border-brand-cream-dark bg-[#F8F8FD] p-3 font-mono text-xs"
            />
            <Button onClick={() => void handleCreate()}>Save Draft Pack</Button>
          </CardContent>
        </Card>
      ) : null}

      {loading ? (
        <div className="flex justify-center py-10">
          <Spinner />
        </div>
      ) : (
        <div className="space-y-3">
          {packs.map((pack) => (
            <Card key={pack.id}>
              <CardContent className="flex flex-wrap items-center justify-between gap-3 p-4">
                <div className="space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-bold text-brand-ink">{pack.title_en}</span>
                    <span className="urdu-text text-xs font-bold text-brand-muted">
                      ({pack.title_ur})
                    </span>
                    <Badge variant="blue">{pack.activity_slug.replace("_", " ")}</Badge>
                    <Badge
                      variant={
                        pack.verification_status === "verified" ? "green" : "yellow"
                      }
                    >
                      {pack.verification_status}
                    </Badge>
                    <Badge variant={pack.is_published ? "green" : "cream"}>
                      {pack.is_published ? "Published" : "Unpublished"}
                    </Badge>
                  </div>
                  <p className="text-xs text-brand-muted">
                    Code: <code>{pack.code}</code> · {pack.difficulty}
                    {pack.source_reference ? ` · ${pack.source_reference}` : ""}
                  </p>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  {pack.verification_status !== "verified" ? (
                    <Button
                      size="sm"
                      variant="soft"
                      onClick={() => void handleVerify(pack)}
                    >
                      <ShieldCheck className="h-3.5 w-3.5" />
                      Verify
                    </Button>
                  ) : null}
                  <Button
                    size="sm"
                    variant="outline"
                    disabled={pack.verification_status !== "verified" && !pack.is_published}
                    onClick={() => void handleTogglePublish(pack)}
                  >
                    {pack.is_published ? (
                      <>
                        <Globe className="h-3.5 w-3.5" /> Unpublish
                      </>
                    ) : (
                      <>
                        <CheckCircle2 className="h-3.5 w-3.5" /> Publish
                      </>
                    )}
                  </Button>
                  <Button size="sm" variant="outline" onClick={() => void handleDelete(pack)}>
                    <Trash2 className="h-3.5 w-3.5" />
                  </Button>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
