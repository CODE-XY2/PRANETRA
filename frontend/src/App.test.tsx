import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { AuthProvider } from "./context/AuthContext";
import { LanguageProvider } from "./context/LanguageContext";
import { ThemeProvider } from "./context/ThemeContext";
import { ToastProvider } from "./context/ToastContext";
import { LandingPage } from "./pages/LandingPage";
import { PrivacyPolicyPage } from "./pages/PrivacyPolicyPage";

describe("PRANETRA Landing & Privacy Policy Refinement", () => {
  beforeEach(() => {
    window.localStorage.clear();
    document.documentElement.classList.remove("dark");
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: false,
        status: 401,
        text: async () => JSON.stringify({ detail: "Not authenticated" }),
      })
    );
  });

  it("renders minimal landing page with footer Privacy Policy link, Hindi/English switch, and Dark Mode", async () => {
    render(
      <ThemeProvider>
        <LanguageProvider>
          <MemoryRouter initialEntries={["/"]}>
            <ToastProvider>
              <AuthProvider>
                <Routes>
                  <Route path="/" element={<LandingPage />} />
                  <Route path="/privacy" element={<PrivacyPolicyPage />} />
                </Routes>
              </AuthProvider>
            </ToastProvider>
          </MemoryRouter>
        </LanguageProvider>
      </ThemeProvider>
    );

    await waitFor(() => {
      expect(screen.getByText(/Smarter Healthcare\. Better Connected\./i)).toBeInTheDocument();
    });

    // Official Pranetra logo image renders with accessible alt text
    const logoImgs = screen.getAllByAltText(/Pranetra — See Health\. Stay Ahead\./i);
    expect(logoImgs.length).toBeGreaterThanOrEqual(1);
    expect(logoImgs[0]).toHaveAttribute("src", "/pranetra-logo.jpg");
    expect(screen.getAllByText(/^PRANETRA$/i).length).toBeGreaterThanOrEqual(1);

    // No top nav links & no removed promotional labels
    expect(screen.queryByRole("navigation", { name: /Primary Navigation/i })).not.toBeInTheDocument();
    expect(screen.queryByText(/Powered by MediGrid Intelligence/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/Persistent PostgreSQL Backend/i)).not.toBeInTheDocument();

    // Footer Privacy Policy link navigates to /privacy
    const privLink = screen.getByRole("link", { name: /Privacy Policy/i });
    expect(privLink).toHaveAttribute("href", "/privacy");
    fireEvent.click(privLink);

    await waitFor(() => {
      expect(screen.getByRole("heading", { name: /^Privacy Policy$/i })).toBeInTheDocument();
    });
    expect(screen.getByText(/Introduction and Purpose of PRANETRA/i)).toBeInTheDocument();
    expect(screen.getByText(/Security Limitations and Prototype Disclaimer/i)).toBeInTheDocument();

    // Hindi switch on /privacy
    fireEvent.click(screen.getByRole("button", { name: "हिंदी" }));
    expect(screen.getByRole("heading", { name: /गोपनीयता नीति/i })).toBeInTheDocument();

    // Dark Mode persistence
    fireEvent.click(screen.getByRole("button", { name: /Switch to dark mode/i }));
    expect(document.documentElement.classList.contains("dark")).toBe(true);
    expect(window.localStorage.getItem("caremesh_theme")).toBe("dark");
  });
});
