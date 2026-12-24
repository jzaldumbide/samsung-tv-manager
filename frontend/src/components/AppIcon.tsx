import { useState } from "react";
import type { TvApp } from "../types";

interface Props {
  app: TvApp;
  size?: "sm" | "md" | "lg";
}

function BrandVector({ appKey, monogram, accent }: { appKey: string; monogram: string; accent: string }) {
  switch (appKey) {
    case "youtube":
      return (
        <div className="flex h-full w-full items-center justify-center bg-gradient-to-br from-[#FF1E1E] to-[#B90000]">
          <svg viewBox="0 0 48 48" className="h-7 w-7" aria-hidden="true">
            <rect x="4" y="11" width="40" height="26" rx="7" fill="#FFFFFF" />
            <polygon points="20,18 32,24 20,30" fill="#E60000" />
          </svg>
        </div>
      );
    case "netflix":
      return (
        <div className="flex h-full w-full items-center justify-center bg-[#0B0B0D]">
          <svg viewBox="0 0 48 48" className="h-8 w-8" aria-hidden="true">
            <path d="M13 8h6.5v32H13z" fill="#B20710" />
            <path d="M28.5 8H35v32h-6.5z" fill="#B20710" />
            <path d="M13 8h6.8L35 40h-6.8z" fill="#E50914" />
          </svg>
        </div>
      );
    case "disney_plus":
      return (
        <div className="flex h-full w-full items-center justify-center bg-gradient-to-br from-[#061849] via-[#0B3593] to-[#1164D8]">
          <svg viewBox="0 0 48 48" className="h-9 w-9" aria-hidden="true">
            <path
              d="M9 22 C16 11, 33 11, 39 21"
              fill="none"
              stroke="#67E8F9"
              strokeWidth="2.4"
              strokeLinecap="round"
            />
            <text
              x="21"
              y="33"
              textAnchor="middle"
              fill="#FFFFFF"
              fontSize="14"
              fontWeight="800"
              fontFamily="system-ui, sans-serif"
            >
              D
            </text>
            <path d="M33 23v8M29 27h8" stroke="#FFFFFF" strokeWidth="2.6" strokeLinecap="round" />
          </svg>
        </div>
      );
    case "prime_video":
      return (
        <div className="flex h-full w-full items-center justify-center bg-gradient-to-br from-[#00A8E1] to-[#005B9F]">
          <svg viewBox="0 0 48 48" className="h-9 w-9" aria-hidden="true">
            <text
              x="24"
              y="23"
              textAnchor="middle"
              fill="#FFFFFF"
              fontSize="11"
              fontWeight="800"
              fontFamily="system-ui, sans-serif"
            >
              prime
            </text>
            <path
              d="M11 29 C18 35, 30 35, 37 29"
              fill="none"
              stroke="#FFFFFF"
              strokeWidth="2.8"
              strokeLinecap="round"
            />
            <path
              d="M33 27.5 L38 28.8 L35.5 33.5"
              fill="none"
              stroke="#FFFFFF"
              strokeWidth="2.5"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </svg>
        </div>
      );
    case "plex":
      return (
        <div className="flex h-full w-full items-center justify-center bg-gradient-to-br from-[#1F2126] to-[#111216]">
          <svg viewBox="0 0 48 48" className="h-8 w-8" aria-hidden="true">
            <polygon points="15,9 25,9 35,24 25,39 15,39 25,24" fill="#E5A00D" />
          </svg>
        </div>
      );
    case "spotify":
      return (
        <div className="flex h-full w-full items-center justify-center bg-gradient-to-br from-[#1ED760] to-[#15883E]">
          <svg viewBox="0 0 48 48" className="h-8 w-8" aria-hidden="true">
            <path
              d="M12 19 C20 16, 30 17, 37 21"
              fill="none"
              stroke="#081C0E"
              strokeWidth="3.3"
              strokeLinecap="round"
            />
            <path
              d="M14 26 C21 23.5, 29 24.5, 35 27.5"
              fill="none"
              stroke="#081C0E"
              strokeWidth="2.9"
              strokeLinecap="round"
            />
            <path
              d="M16 32.5 C21.5 30.8, 28 31.5, 32.5 34"
              fill="none"
              stroke="#081C0E"
              strokeWidth="2.5"
              strokeLinecap="round"
            />
          </svg>
        </div>
      );
    case "hbo_max":
      return (
        <div className="flex h-full w-full items-center justify-center bg-gradient-to-br from-[#1B1F6B] via-[#3A27A8] to-[#0E1138]">
          <svg viewBox="0 0 48 48" className="h-9 w-9" aria-hidden="true">
            <text
              x="24"
              y="29"
              textAnchor="middle"
              fill="#FFFFFF"
              fontSize="14.5"
              fontWeight="900"
              letterSpacing="-0.5"
              fontFamily="system-ui, sans-serif"
            >
              max
            </text>
          </svg>
        </div>
      );
    case "apple_tv":
      return (
        <div className="flex h-full w-full items-center justify-center bg-gradient-to-br from-[#27272A] to-[#09090B]">
          <svg viewBox="0 0 48 48" className="h-9 w-9" aria-hidden="true">
            <text
              x="24"
              y="30"
              textAnchor="middle"
              fill="#FFFFFF"
              fontSize="14"
              fontWeight="700"
              fontFamily="-apple-system, system-ui, sans-serif"
            >
              tv+
            </text>
          </svg>
        </div>
      );
    case "paramount_plus":
      return (
        <div className="flex h-full w-full items-center justify-center bg-gradient-to-br from-[#0064FF] to-[#002E8A]">
          <svg viewBox="0 0 48 48" className="h-9 w-9" aria-hidden="true">
            <polygon points="10,36 24,14 38,36" fill="#FFFFFF" opacity="0.92" />
            <polygon points="18,36 24,24 30,36" fill="#0047C2" />
            <circle cx="13" cy="18" r="1.4" fill="#FFFFFF" />
            <circle cx="18" cy="12" r="1.4" fill="#FFFFFF" />
            <circle cx="24" cy="10" r="1.5" fill="#FFFFFF" />
            <circle cx="30" cy="12" r="1.4" fill="#FFFFFF" />
            <circle cx="35" cy="18" r="1.4" fill="#FFFFFF" />
          </svg>
        </div>
      );
    case "pluto_tv":
      return (
        <div className="flex h-full w-full items-center justify-center bg-[#111111]">
          <svg viewBox="0 0 48 48" className="h-9 w-9" aria-hidden="true">
            <circle cx="15" cy="17" r="4" fill="#FFF200" />
            <circle cx="25" cy="17" r="4" fill="#00D2FF" />
            <circle cx="34" cy="17" r="3.5" fill="#FF3B30" />
            <text
              x="24"
              y="34"
              textAnchor="middle"
              fill="#FFFFFF"
              fontSize="11.5"
              fontWeight="800"
              fontFamily="system-ui, sans-serif"
            >
              pluto
            </text>
          </svg>
        </div>
      );
    case "tubi":
      return (
        <div className="flex h-full w-full items-center justify-center bg-gradient-to-br from-[#FA382F] to-[#FF6B00]">
          <svg viewBox="0 0 48 48" className="h-9 w-9" aria-hidden="true">
            <text
              x="24"
              y="30"
              textAnchor="middle"
              fill="#FFFFFF"
              fontSize="15"
              fontWeight="900"
              fontFamily="system-ui, sans-serif"
            >
              tubi
            </text>
          </svg>
        </div>
      );
    case "vix":
      return (
        <div className="flex h-full w-full items-center justify-center bg-gradient-to-br from-[#FF6A00] to-[#E63900]">
          <svg viewBox="0 0 48 48" className="h-9 w-9" aria-hidden="true">
            <text
              x="24"
              y="31"
              textAnchor="middle"
              fill="#FFFFFF"
              fontSize="17"
              fontWeight="900"
              fontFamily="system-ui, sans-serif"
            >
              ViX
            </text>
          </svg>
        </div>
      );
    case "directv_go":
      return (
        <div className="flex h-full w-full items-center justify-center bg-gradient-to-br from-[#00A3E0] to-[#003366]">
          <svg viewBox="0 0 48 48" className="h-9 w-9" aria-hidden="true">
            <text
              x="24"
              y="30"
              textAnchor="middle"
              fill="#FFFFFF"
              fontSize="14.5"
              fontWeight="900"
              fontFamily="system-ui, sans-serif"
            >
              DGO
            </text>
          </svg>
        </div>
      );
    case "mcafee":
      return (
        <div className="flex h-full w-full items-center justify-center bg-gradient-to-br from-[#D51920] to-[#8C0B10]">
          <svg viewBox="0 0 48 48" className="h-8 w-8" aria-hidden="true">
            <path d="M24 7 L38 13 V25 C38 33 32 38 24 42 C16 38 10 33 10 25 V13 Z" fill="#FFFFFF" />
            <path d="M17 18 L24 26 L31 18 V30 H27 V24 L24 28 L21 24 V30 H17 Z" fill="#C01818" />
          </svg>
        </div>
      );
    case "browser":
      return (
        <div className="flex h-full w-full items-center justify-center bg-gradient-to-br from-[#38BDF8] to-[#2563EB]">
          <svg viewBox="0 0 48 48" className="h-8 w-8" aria-hidden="true">
            <circle cx="24" cy="24" r="14" fill="none" stroke="#FFFFFF" strokeWidth="2.6" />
            <ellipse cx="24" cy="24" rx="6.5" ry="14" fill="none" stroke="#FFFFFF" strokeWidth="2.2" />
            <line x1="10" y1="24" x2="38" y2="24" stroke="#FFFFFF" strokeWidth="2.2" />
          </svg>
        </div>
      );
    default:
      return (
        <div
          className="flex h-full w-full items-center justify-center text-sm font-extrabold tracking-tight text-white"
          style={{
            background: `linear-gradient(135deg, ${accent}, ${accent}bb)`,
          }}
        >
          {monogram}
        </div>
      );
  }
}

export function AppIcon({ app, size = "md" }: Props) {
  const [imgFailed, setImgFailed] = useState(false);

  const dims =
    size === "sm"
      ? "h-10 w-10 rounded-xl"
      : size === "lg"
        ? "h-14 w-14 rounded-2xl"
        : "h-13 w-13 rounded-2xl";

  const showRealIcon = Boolean(app.icon_url) && !imgFailed;

  return (
    <div
      className={`${dims} relative shrink-0 overflow-hidden bg-[var(--bg-subtle)] shadow-md ring-1 ring-white/12`}
    >
      {showRealIcon ? (
        <img
          src={app.icon_url!}
          alt={`Ícono de ${app.name}`}
          loading="lazy"
          decoding="async"
          onError={() => setImgFailed(true)}
          className="h-full w-full object-cover"
        />
      ) : (
        <BrandVector appKey={app.app_key} monogram={app.monogram} accent={app.accent} />
      )}
    </div>
  );
}
