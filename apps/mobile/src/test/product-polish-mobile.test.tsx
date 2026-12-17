import { render } from "@testing-library/react-native";
import React from "react";

import {
  MobileMascot,
  getMobileStudentLevel,
  getMobileSubjectTheme,
} from "@/components/MobileMascot";
import { Colors } from "@/theme/tokens";

describe("Product Polish — Native Mobile Mascot, Levels & Subject Themes", () => {
  it("renders Zaki natively with speech bubble and accessibility label", () => {
    const { getByLabelText, getByText } = render(
      <MobileMascot
        mood="cheering"
        size="md"
        speechBubble="Awesome streak! Keep going!"
      />
    );

    expect(getByLabelText("Zaki study companion feeling cheering")).toBeTruthy();
    expect(getByText(/Awesome streak! Keep going!/)).toBeTruthy();
  });

  it("computes consistent student XP levels and brand-palette subject themes", () => {
    expect(getMobileStudentLevel(0)).toMatchObject({
      level: 1,
      title: "Curious Explorer",
    });
    expect(getMobileStudentLevel(300)).toMatchObject({
      level: 3,
      title: "Concept Achiever",
    });
    expect(getMobileStudentLevel(1250)).toMatchObject({
      level: 5,
      title: "Syllabus Champion",
    });

    expect(getMobileSubjectTheme("Physics").accentColor).toBe(Colors.primaryBlue);
    expect(getMobileSubjectTheme("Chemistry").accentColor).toBe(Colors.accentCoral);
    expect(getMobileSubjectTheme("Biology").accentColor).toBe(Colors.learningGreenDark);
  });
});
