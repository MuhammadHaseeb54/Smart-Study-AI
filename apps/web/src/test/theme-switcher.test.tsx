import { fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it } from "vitest";

import { ThemeAmbientBackdrop } from "@/components/theme/theme-ambient-backdrop";
import { ThemeBootstrap } from "@/components/theme/theme-bootstrap";
import { ThemeSwitcher } from "@/components/theme/theme-switcher";
import { useThemeStore } from "@/store/theme-store";

describe("3-Mode Theme System (Light, Dark, Colorful)", () => {
  beforeEach(() => {
    window.localStorage.clear();
    document.documentElement.removeAttribute("data-theme");
    document.documentElement.classList.remove("dark");
    useThemeStore.setState({ mode: "colorful", hydrated: false });
  });

  it("switches between Light, Dark, and Colorful modes and persists selection", () => {
    render(
      <>
        <ThemeBootstrap />
        <ThemeAmbientBackdrop />
        <ThemeSwitcher />
      </>,
    );

    expect(document.documentElement.getAttribute("data-theme")).toBe("colorful");
    expect(document.documentElement.classList.contains("dark")).toBe(false);

    fireEvent.click(screen.getByTitle("Dark mode"));
    expect(document.documentElement.getAttribute("data-theme")).toBe("dark");
    expect(document.documentElement.classList.contains("dark")).toBe(true);
    expect(window.localStorage.getItem("smartstudy_theme_mode")).toBe("dark");

    fireEvent.click(screen.getByTitle("Light mode"));
    expect(document.documentElement.getAttribute("data-theme")).toBe("light");
    expect(document.documentElement.classList.contains("dark")).toBe(false);
    expect(window.localStorage.getItem("smartstudy_theme_mode")).toBe("light");

    fireEvent.click(screen.getByTitle("Colorful mode"));
    expect(document.documentElement.getAttribute("data-theme")).toBe("colorful");
    expect(document.documentElement.classList.contains("dark")).toBe(false);
    expect(window.localStorage.getItem("smartstudy_theme_mode")).toBe("colorful");
  });

  it("hydrates previously saved theme mode from localStorage on load", () => {
    window.localStorage.setItem("smartstudy_theme_mode", "dark");
    render(<ThemeBootstrap />);

    expect(useThemeStore.getState().mode).toBe("dark");
    expect(document.documentElement.getAttribute("data-theme")).toBe("dark");
    expect(document.documentElement.classList.contains("dark")).toBe(true);
  });
});
