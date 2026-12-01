export const LOGO_URL = "https://customer-assets-wrfwihn1.emergentagent.net/job_lead-radar-37--0qqh0ou9/artifacts/9ab09f58813f16e7_LOGO%20SEM%20FUNDO.png";
export const APP_NAME = "Prisma Lead Monitor";

// O arquivo tem muita margem transparente; recorta só o triângulo num quadrado.
export const PrismaLogo = ({ className = "h-9 w-9", testId }) => (
  <span className={`relative inline-block shrink-0 overflow-hidden ${className}`} data-testid={testId}>
    <img src={LOGO_URL} alt="Prisma" draggable={false}
      style={{ position: "absolute", width: "233%", maxWidth: "none", left: "-67.6%", top: "-107%" }} />
  </span>
);
