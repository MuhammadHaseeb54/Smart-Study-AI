import { Ionicons } from "@expo/vector-icons";
import type {
  AiConversationDetail,
  AiConversationSummary,
  AiFeedbackType,
  AiTutorContextResponse,
  AiTutorMode,
  ChapterProgressItem,
  PreferredLanguage,
} from "@smartstudy/shared-types";
import { useFocusEffect, useRouter } from "expo-router";
import React, { useCallback, useMemo, useRef, useState } from "react";
import {
  ActivityIndicator,
  KeyboardAvoidingView,
  Platform,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import { MobileMascot } from "@/components/MobileMascot";
import { BannerAlert, Card, ErrorView, LoadingView, PillBadge } from "@/components/ui";
import { mobileAiTutorApi } from "@/lib/ai-tutor-api";
import { getMobileErrorMessage } from "@/lib/api-client";
import { mobilePlannerApi } from "@/lib/planner-api";
import { Colors, Radii, Spacing } from "@/theme/tokens";

const LANGUAGES: Array<{ value: PreferredLanguage; label: string }> = [
  { value: "english", label: "English" },
  { value: "roman_urdu", label: "Roman Urdu" },
  { value: "urdu", label: "اردو" },
];

const MODES: Array<{ value: AiTutorMode; label: string }> = [
  { value: "explain", label: "Explain" },
  { value: "beginner", label: "Beginner" },
  { value: "chapter_summary", label: "Summary" },
  { value: "numerical", label: "Numerical" },
  { value: "examples", label: "Examples" },
  { value: "key_terms", label: "Key Terms" },
];

const QUICK_ACTIONS: Array<{
  label: string;
  mode?: AiTutorMode;
  language?: PreferredLanguage;
  promptTemplate: (subjectName: string) => string;
}> = [
  {
    label: "Explain this topic",
    mode: "explain",
    promptTemplate: (subj) => `Explain an important concept from ${subj} in simple steps.`,
  },
  {
    label: "Simple Urdu",
    mode: "beginner",
    language: "urdu",
    promptTemplate: (subj) => `${subj} کا ایک اہم موضوع آسان اردو میں سمجھائیں۔`,
  },
  {
    label: "Roman Urdu",
    mode: "explain",
    language: "roman_urdu",
    promptTemplate: (subj) => `${subj} ka aik ahem topic aasaan Roman Urdu mein samjhao.`,
  },
  {
    label: "Give an example",
    mode: "examples",
    promptTemplate: (subj) => `Give me a simple everyday example from ${subj}.`,
  },
  {
    label: "Short summary",
    mode: "chapter_summary",
    promptTemplate: (subj) => `Create a short bullet-point revision summary for ${subj}.`,
  },
  {
    label: "Explain formula",
    mode: "numerical",
    promptTemplate: (subj) => `Explain an important formula in ${subj} with a worked numerical example.`,
  },
  {
    label: "Practice Qs",
    mode: "key_terms",
    promptTemplate: (subj) => `Give me key terms and practice questions from ${subj}.`,
  },
];

const FEEDBACK_BUTTONS: Array<{ type: AiFeedbackType; label: string; isPositive?: boolean }> = [
  { type: "helpful", label: "Helpful", isPositive: true },
  { type: "not_helpful", label: "Not Helpful" },
  { type: "incorrect", label: "Incorrect" },
  { type: "irrelevant", label: "Irrelevant" },
  { type: "missing_explanation", label: "Missing Explanation" },
  { type: "missing_textbook_reference", label: "Missing Ref" },
];

export default function AiTutorTabScreen() {
  const router = useRouter();
  const [context, setContext] = useState<AiTutorContextResponse | null>(null);
  const [conversations, setConversations] = useState<AiConversationSummary[]>([]);
  const [activeConv, setActiveConv] = useState<AiConversationDetail | null>(null);
  const [chapters, setChapters] = useState<ChapterProgressItem[]>([]);

  const [subjectId, setSubjectId] = useState<string>("");
  const [chapterId, setChapterId] = useState<string>("");
  const [language, setLanguage] = useState<PreferredLanguage>("english");
  const [mode, setMode] = useState<AiTutorMode>("explain");
  const [inputText, setInputText] = useState("");
  const [showHistory, setShowHistory] = useState(false);

  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const initializedRef = useRef(false);

  const loadWorkspace = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [ctxData, convList, chList] = await Promise.all([
        mobileAiTutorApi.getContext(),
        mobileAiTutorApi.listConversations(),
        mobilePlannerApi.getChapterProgress(),
      ]);
      setContext(ctxData);
      setConversations(convList);
      setChapters(chList);
      if (!initializedRef.current) {
        initializedRef.current = true;
        setLanguage(ctxData.preferred_language);
        if (ctxData.subjects.length > 0) {
          setSubjectId(ctxData.subjects[0].id);
        }
        if (convList.length > 0) {
          const detail = await mobileAiTutorApi.getConversation(convList[0].id);
          setActiveConv(detail);
          if (detail.subject_id) setSubjectId(detail.subject_id);
          setChapterId(detail.chapter_id ?? "");
          setLanguage(detail.preferred_language);
        }
      }
    } catch (err) {
      setError(getMobileErrorMessage(err, "Unable to load AI Tutor."));
    } finally {
      setLoading(false);
    }
  }, []);

  useFocusEffect(
    useCallback(() => {
      void loadWorkspace();
    }, [loadWorkspace])
  );

  const subjectChapters = useMemo(
    () => chapters.filter((c) => !subjectId || c.subject_id === subjectId),
    [chapters, subjectId]
  );

  const handleOpenConversation = async (id: string) => {
    setError(null);
    try {
      const detail = await mobileAiTutorApi.getConversation(id);
      setActiveConv(detail);
      setSubjectId(detail.subject_id ?? "");
      setChapterId(detail.chapter_id ?? "");
      setLanguage(detail.preferred_language);
      setShowHistory(false);
    } catch (err) {
      setError(getMobileErrorMessage(err, "Unable to open conversation."));
    }
  };

  const handleDeleteConversation = async (id: string) => {
    try {
      await mobileAiTutorApi.deleteConversation(id);
      setConversations((prev) => prev.filter((c) => c.id !== id));
      if (activeConv?.id === id) setActiveConv(null);
    } catch (err) {
      setError(getMobileErrorMessage(err, "Unable to delete conversation."));
    }
  };

  const handleSend = async (overrideText?: string) => {
    const question = (overrideText ?? inputText).trim();
    if (question.length < 2 || sending) return;

    setSending(true);
    setError(null);
    try {
      let convId = activeConv?.id;
      if (!convId) {
        const created = await mobileAiTutorApi.createConversation({
          subject_id: subjectId || null,
          chapter_id: chapterId || null,
          preferred_language: language,
        });
        convId = created.id;
      }

      const res = await mobileAiTutorApi.sendMessage(convId, {
        content: question,
        tutor_mode: mode,
        language,
        subject_id: subjectId || null,
        chapter_id: chapterId || null,
      });

      const [updatedDetail, updatedList] = await Promise.all([
        mobileAiTutorApi.getConversation(res.conversation_id),
        mobileAiTutorApi.listConversations(),
      ]);
      setActiveConv(updatedDetail);
      setConversations(updatedList);
      if (!overrideText) setInputText("");
    } catch (err) {
      // Preserve student's unsent question on error so they can retry!
      setError(getMobileErrorMessage(err, "AI Tutor is temporarily unavailable. Please retry."));
    } finally {
      setSending(false);
    }
  };

  const handleFeedback = async (messageId: string, feedbackType: AiFeedbackType) => {
    try {
      const saved = await mobileAiTutorApi.submitFeedback(messageId, {
        feedback_type: feedbackType,
      });
      setActiveConv((prev) =>
        prev
          ? {
              ...prev,
              messages: prev.messages.map((m) =>
                m.id === messageId ? { ...m, student_feedback: saved } : m
              ),
            }
          : prev
      );
    } catch (err) {
      setError(getMobileErrorMessage(err, "Unable to submit feedback."));
    }
  };

  if (loading && !context) {
    return <LoadingView label="Loading textbook-grounded AI Tutor..." />;
  }

  if (error && !context) {
    return <ErrorView message={error} onRetry={() => void loadWorkspace()} />;
  }

  if (!context) {
    return <ErrorView message="AI Tutor context unavailable." onRetry={() => void loadWorkspace()} />;
  }

  return (
    <SafeAreaView style={styles.safe}>
      <KeyboardAvoidingView
        style={{ flex: 1 }}
        behavior={Platform.OS === "ios" ? "padding" : "height"}
      >
        {/* Header with Zaki Companion */}
        <View style={styles.header}>
          <MobileMascot mood={sending ? "thinking" : "happy"} size="sm" compact />
          <View style={{ flex: 1 }}>
            <Text style={styles.headerTitle}>Ask Zaki • AI Tutor</Text>
            <Text style={styles.headerSub}>
              {context.academic_class.name} • {context.board.name} • {context.indexed_books_count}{" "}
              indexed
            </Text>
          </View>
          <Pressable
            onPress={() => setShowHistory((prev) => !prev)}
            style={styles.headerBtn}
          >
            <Ionicons name="chatbubbles-outline" size={16} color={Colors.white} />
            <Text style={styles.headerBtnText}>Chats ({conversations.length})</Text>
          </Pressable>
          <Pressable
            onPress={() => {
              setActiveConv(null);
              setShowHistory(false);
            }}
            style={styles.headerBtnCoral}
          >
            <Ionicons name="add" size={16} color={Colors.white} />
            <Text style={styles.headerBtnText}>New</Text>
          </Pressable>
        </View>

        <ScrollView
          contentContainerStyle={styles.scrollBody}
          keyboardShouldPersistTaps="handled"
          showsVerticalScrollIndicator={false}
        >
          {error ? <BannerAlert message={error} type="error" /> : null}

          {/* Collapsible Conversation History */}
          {showHistory ? (
            <Card style={{ gap: 8 }}>
              <Text style={styles.sectionLabel}>Saved Conversations (Synced with Web)</Text>
              {conversations.length === 0 ? (
                <Text style={styles.mutedText}>No conversations yet.</Text>
              ) : (
                conversations.map((conv) => (
                  <View key={conv.id} style={styles.historyRow}>
                    <Pressable
                      onPress={() => void handleOpenConversation(conv.id)}
                      style={{ flex: 1 }}
                    >
                      <Text style={styles.boldText} numberOfLines={1}>
                        {conv.title}
                      </Text>
                      <Text style={styles.mutedSmall}>
                        {conv.subject_name ?? "All"} • {conv.preferred_language.replace("_", " ")} •{" "}
                        {conv.message_count} msgs
                      </Text>
                    </Pressable>
                    <Pressable onPress={() => void handleDeleteConversation(conv.id)}>
                      <Ionicons name="trash-outline" size={18} color={Colors.accentCoral} />
                    </Pressable>
                  </View>
                ))
              )}
            </Card>
          ) : null}

          {/* Subject / Language / Mode Filters */}
          <Card style={{ gap: 10 }}>
            <Text style={styles.sectionLabel}>Subject</Text>
            <ScrollView horizontal showsHorizontalScrollIndicator={false}>
              <View style={styles.chipRow}>
                {context.subjects.map((subj) => {
                  const active = subjectId === subj.id;
                  return (
                    <Pressable
                      key={subj.id}
                      onPress={() => {
                        setSubjectId(subj.id);
                        setChapterId("");
                      }}
                      style={[styles.chip, active ? styles.chipActive : null]}
                    >
                      <Text style={[styles.chipText, active ? styles.chipTextActive : null]}>
                        {subj.name}
                      </Text>
                    </Pressable>
                  );
                })}
              </View>
            </ScrollView>

            {subjectChapters.length > 0 ? (
              <>
                <Text style={styles.sectionLabel}>Chapter (Optional)</Text>
                <ScrollView horizontal showsHorizontalScrollIndicator={false}>
                  <View style={styles.chipRow}>
                    <Pressable
                      onPress={() => setChapterId("")}
                      style={[styles.chip, !chapterId ? styles.chipActive : null]}
                    >
                      <Text style={[styles.chipText, !chapterId ? styles.chipTextActive : null]}>
                        All Chapters
                      </Text>
                    </Pressable>
                    {subjectChapters.map((ch) => {
                      const active = chapterId === ch.chapter_id;
                      return (
                        <Pressable
                          key={ch.chapter_id}
                          onPress={() => setChapterId(ch.chapter_id)}
                          style={[styles.chip, active ? styles.chipActive : null]}
                        >
                          <Text style={[styles.chipText, active ? styles.chipTextActive : null]}>
                            Ch. {ch.chapter_number}: {ch.chapter_title}
                          </Text>
                        </Pressable>
                      );
                    })}
                  </View>
                </ScrollView>
              </>
            ) : null}

            <View style={styles.dualRow}>
              <View style={{ flex: 1, gap: 6 }}>
                <Text style={styles.sectionLabel}>Language</Text>
                <View style={styles.chipRow}>
                  {LANGUAGES.map((l) => {
                    const active = language === l.value;
                    return (
                      <Pressable
                        key={l.value}
                        onPress={() => setLanguage(l.value)}
                        style={[styles.chipSmall, active ? styles.chipActive : null]}
                      >
                        <Text style={[styles.chipText, active ? styles.chipTextActive : null]}>
                          {l.label}
                        </Text>
                      </Pressable>
                    );
                  })}
                </View>
              </View>
            </View>

            <Text style={styles.sectionLabel}>Mode</Text>
            <ScrollView horizontal showsHorizontalScrollIndicator={false}>
              <View style={styles.chipRow}>
                {MODES.map((m) => {
                  const active = mode === m.value;
                  return (
                    <Pressable
                      key={m.value}
                      onPress={() => setMode(m.value)}
                      style={[styles.chipSmall, active ? styles.chipCoral : null]}
                    >
                      <Text style={[styles.chipText, active ? styles.chipTextActive : null]}>
                        {m.label}
                      </Text>
                    </Pressable>
                  );
                })}
              </View>
            </ScrollView>
            <Text style={styles.sectionLabel}>Quick Study Actions</Text>
            <ScrollView horizontal showsHorizontalScrollIndicator={false}>
              <View style={styles.chipRow}>
                {QUICK_ACTIONS.map((act) => (
                  <Pressable
                    key={act.label}
                    onPress={() => {
                      const subjName =
                        context.subjects.find((s) => s.id === subjectId)?.name ?? "my syllabus";
                      if (act.mode) setMode(act.mode);
                      if (act.language) setLanguage(act.language);
                      setInputText(act.promptTemplate(subjName));
                    }}
                    style={styles.quickActionChip}
                  >
                    <Text style={styles.quickActionText}>{act.label}</Text>
                  </Pressable>
                ))}
              </View>
            </ScrollView>
          </Card>

          {/* Messages or Empty Suggestions */}
          {!activeConv || activeConv.messages.length === 0 ? (
            <Card style={{ gap: 10 }}>
              <MobileMascot
                mood="waving"
                size="md"
                speechBubble={`Assalam-o-Alaikum, ${context.first_name}! Ask me anything from your ${context.academic_class.name} textbooks.`}
              />
              <Text style={styles.welcomeTitle}>
                Assalam-o-Alaikum, {context.first_name}!
              </Text>
              <Text style={styles.mutedText}>
                Ask any syllabus question in English, Urdu, or Roman Urdu. Tap a suggestion below to
                get started:
              </Text>
              {context.suggested_questions.map((prompt) => (
                <Pressable
                  key={prompt}
                  onPress={() => void handleSend(prompt)}
                  style={styles.suggestionBtn}
                >
                  <Ionicons name="sparkles-outline" size={16} color={Colors.primaryBlue} />
                  <Text style={styles.suggestionText}>{prompt}</Text>
                </Pressable>
              ))}
            </Card>
          ) : (
            activeConv.messages.map((msg) => {
              const isUser = msg.role === "user";
              const isUrdu = msg.response_language === "urdu";
              const grounded = msg.grounding_status === "textbook_grounded";

              if (isUser) {
                return (
                  <View key={msg.id} style={styles.userBubble}>
                    <Text
                      style={[
                        styles.userBubbleText,
                        isUrdu ? styles.rtlText : styles.ltrText,
                      ]}
                    >
                      {msg.content}
                    </Text>
                  </View>
                );
              }

              return (
                <Card key={msg.id} style={{ gap: 10 }}>
                  <View style={styles.rowBetween}>
                    <View style={styles.assistantHeaderLeft}>
                      <MobileMascot
                        mood={grounded ? "happy" : "encouraging"}
                        size="sm"
                        compact
                      />
                      <PillBadge
                        label={grounded ? "Textbook Grounded" : "No Textbook Match"}
                        tone={grounded ? "green" : "coral"}
                      />
                    </View>
                    <Text style={styles.mutedSmall}>{msg.tutor_mode.replace("_", " ")}</Text>
                  </View>

                  <Text
                    style={[
                      styles.assistantText,
                      isUrdu ? styles.rtlText : styles.ltrText,
                    ]}
                  >
                    {msg.content}
                  </Text>

                  {/* Sources */}
                  {msg.sources.length > 0 ? (
                    <View style={styles.sourcesBox}>
                      <Text style={styles.sectionLabel}>Verified Textbook Sources</Text>
                      {msg.sources.map((src, idx) => (
                        <Pressable
                          key={src.id}
                          onPress={() => {
                            if (src.book_id) {
                              router.push({
                                pathname: "/book/[bookId]",
                                params: { bookId: src.book_id },
                              });
                            }
                          }}
                          style={styles.sourceItem}
                        >
                          <Text style={styles.sourceTitle}>
                            [Source {idx + 1}] {src.resource_title}
                            {src.page_start ? ` — Page ${src.page_start}` : ""}
                          </Text>
                          {src.chapter_title ? (
                            <Text style={styles.sourceSub}>{src.chapter_title}</Text>
                          ) : null}
                        </Pressable>
                      ))}
                    </View>
                  ) : null}

                  {/* Follow-up suggestions */}
                  {msg.follow_up_suggestions.length > 0 ? (
                    <View style={{ gap: 6 }}>
                      <Text style={styles.sectionLabel}>Follow-Up Questions</Text>
                      <View style={styles.chipRow}>
                        {msg.follow_up_suggestions.map((sug) => (
                          <Pressable
                            key={sug}
                            onPress={() => void handleSend(sug)}
                            style={styles.followUpChip}
                          >
                            <Text style={styles.followUpText}>{sug}</Text>
                          </Pressable>
                        ))}
                      </View>
                    </View>
                  ) : null}

                  {/* Feedback (Part 4.F complete controls) */}
                  <View style={styles.feedbackRow}>
                    {FEEDBACK_BUTTONS.map((fb) => {
                      const active = msg.student_feedback?.feedback_type === fb.type;
                      return (
                        <Pressable
                          key={fb.type}
                          onPress={() => void handleFeedback(msg.id, fb.type)}
                          style={[
                            styles.fbBtn,
                            active ? (fb.isPositive ? styles.fbBtnActive : styles.fbBtnCoral) : null,
                          ]}
                        >
                          <Text
                            style={[
                              styles.fbBtnText,
                              active ? { color: Colors.white } : null,
                            ]}
                          >
                            {fb.label}
                          </Text>
                        </Pressable>
                      );
                    })}
                  </View>
                </Card>
              );
            })
          )}

          {sending ? (
            <View style={styles.thinkingRow}>
              <ActivityIndicator color={Colors.primaryBlue} size="small" />
              <Text style={styles.thinkingText}>Searching textbooks &amp; writing answer...</Text>
            </View>
          ) : null}
        </ScrollView>

        {/* Bottom Input Bar */}
        <View style={styles.composer}>
          <TextInput
            value={inputText}
            onChangeText={setInputText}
            placeholder={
              language === "urdu"
                ? "اپنا سوال یہاں لکھیں..."
                : "Ask a textbook question..."
            }
            placeholderTextColor={Colors.mutedText}
            multiline
            style={[styles.input, language === "urdu" ? styles.rtlText : styles.ltrText]}
          />
          <Pressable
            testID="mobile-tutor-send"
            disabled={sending || inputText.trim().length < 2}
            onPress={() => void handleSend()}
            style={[
              styles.sendBtn,
              sending || inputText.trim().length < 2 ? { opacity: 0.5 } : null,
            ]}
          >
            <Ionicons name="send" size={18} color={Colors.white} />
          </Pressable>
        </View>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: Colors.warmBackground },
  header: {
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
    backgroundColor: Colors.primaryBlue,
    paddingHorizontal: Spacing.md,
    paddingVertical: 14,
  },
  headerTitle: { color: Colors.white, fontSize: 20, fontWeight: "800" },
  headerSub: { color: "rgba(255,255,255,0.82)", fontSize: 11, fontWeight: "600" },
  headerBtn: {
    flexDirection: "row",
    alignItems: "center",
    gap: 4,
    backgroundColor: "rgba(255,255,255,0.18)",
    paddingHorizontal: 10,
    paddingVertical: 7,
    borderRadius: Radii.sm,
  },
  headerBtnCoral: {
    flexDirection: "row",
    alignItems: "center",
    gap: 3,
    backgroundColor: Colors.accentCoral,
    paddingHorizontal: 10,
    paddingVertical: 7,
    borderRadius: Radii.sm,
  },
  headerBtnText: { color: Colors.white, fontSize: 12, fontWeight: "700" },
  scrollBody: { padding: Spacing.md, gap: 12, paddingBottom: 24 },
  sectionLabel: {
    fontSize: 11,
    fontWeight: "800",
    color: Colors.mutedText,
    textTransform: "uppercase",
    letterSpacing: 0.4,
  },
  historyRow: {
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
    borderTopWidth: 1,
    borderTopColor: Colors.warmBackground,
    paddingTop: 8,
  },
  boldText: { fontSize: 14, fontWeight: "700", color: Colors.darkText },
  mutedText: { fontSize: 13, color: Colors.mutedText, lineHeight: 19 },
  mutedSmall: { fontSize: 11, color: Colors.mutedText },
  dualRow: { flexDirection: "row", gap: 10 },
  chipRow: { flexDirection: "row", flexWrap: "wrap", gap: 6 },
  chip: {
    paddingHorizontal: 12,
    paddingVertical: 7,
    borderRadius: Radii.pill,
    borderWidth: 1,
    borderColor: Colors.warmBorder,
    backgroundColor: Colors.white,
  },
  chipSmall: {
    paddingHorizontal: 10,
    paddingVertical: 6,
    borderRadius: Radii.pill,
    borderWidth: 1,
    borderColor: Colors.warmBorder,
    backgroundColor: Colors.white,
  },
  chipActive: { backgroundColor: Colors.primaryBlue, borderColor: Colors.primaryBlue },
  chipCoral: { backgroundColor: Colors.accentCoral, borderColor: Colors.accentCoral },
  chipText: { fontSize: 12, fontWeight: "700", color: Colors.darkText },
  chipTextActive: { color: Colors.white },
  welcomeTitle: { fontSize: 18, fontWeight: "800", color: Colors.darkText },
  suggestionBtn: {
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
    padding: 12,
    borderRadius: Radii.md,
    backgroundColor: Colors.primaryBlueSoft,
  },
  suggestionText: { flex: 1, fontSize: 13, fontWeight: "700", color: Colors.primaryBlue },
  userBubble: {
    alignSelf: "flex-end",
    maxWidth: "85%",
    backgroundColor: Colors.primaryBlue,
    borderRadius: Radii.lg,
    borderTopRightRadius: 4,
    padding: 14,
  },
  userBubbleText: { color: Colors.white, fontSize: 14, lineHeight: 21 },
  rowBetween: { flexDirection: "row", justifyContent: "space-between", alignItems: "center" },
  assistantHeaderLeft: { flexDirection: "row", alignItems: "center", gap: 8 },
  quickActionChip: {
    paddingHorizontal: 11,
    paddingVertical: 6,
    borderRadius: Radii.pill,
    backgroundColor: Colors.primaryBlueSoft,
    borderWidth: 1,
    borderColor: Colors.primaryBlue,
  },
  quickActionText: { fontSize: 11, fontWeight: "700", color: Colors.primaryBlue },
  assistantText: { fontSize: 14, color: Colors.darkText, lineHeight: 22 },
  ltrText: { textAlign: "left", writingDirection: "ltr" },
  rtlText: { textAlign: "right", writingDirection: "rtl", lineHeight: 28 },
  sourcesBox: {
    borderTopWidth: 1,
    borderTopColor: Colors.warmBackground,
    paddingTop: 10,
    gap: 6,
  },
  sourceItem: {
    backgroundColor: Colors.warmBackground,
    borderRadius: Radii.sm,
    padding: 10,
    gap: 2,
  },
  sourceTitle: { fontSize: 12, fontWeight: "800", color: Colors.primaryBlue },
  sourceSub: { fontSize: 11, fontWeight: "600", color: Colors.darkText },
  followUpChip: {
    backgroundColor: Colors.primaryBlueSoft,
    borderRadius: Radii.md,
    paddingHorizontal: 10,
    paddingVertical: 7,
  },
  followUpText: { fontSize: 12, fontWeight: "700", color: Colors.primaryBlue },
  feedbackRow: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: 8,
    borderTopWidth: 1,
    borderTopColor: Colors.warmBackground,
    paddingTop: 8,
  },
  fbBtn: {
    backgroundColor: Colors.warmBackground,
    paddingHorizontal: 10,
    paddingVertical: 6,
    borderRadius: Radii.sm,
  },
  fbBtnActive: { backgroundColor: Colors.learningGreen },
  fbBtnCoral: { backgroundColor: Colors.accentCoral },
  fbBtnText: { fontSize: 11, fontWeight: "700", color: Colors.darkText },
  thinkingRow: {
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
    padding: 12,
    borderRadius: Radii.md,
    backgroundColor: Colors.white,
  },
  thinkingText: { fontSize: 12, fontWeight: "700", color: Colors.primaryBlue },
  composer: {
    flexDirection: "row",
    alignItems: "flex-end",
    gap: 8,
    padding: 10,
    borderTopWidth: 1,
    borderTopColor: Colors.warmBorder,
    backgroundColor: Colors.white,
  },
  input: {
    flex: 1,
    maxHeight: 96,
    minHeight: 42,
    backgroundColor: Colors.warmBackground,
    borderRadius: Radii.md,
    paddingHorizontal: 12,
    paddingVertical: 10,
    fontSize: 14,
    color: Colors.darkText,
  },
  sendBtn: {
    width: 44,
    height: 44,
    borderRadius: Radii.md,
    backgroundColor: Colors.primaryBlue,
    alignItems: "center",
    justifyContent: "center",
  },
});
