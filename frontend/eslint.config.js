import ts from "typescript-eslint";
export default ts.config(
  {
    ignores: [
      "dist/**",
      "playwright-report/**",
      "test-results/**",
      "node_modules/**",
    ],
  },
  ...ts.configs.recommended,
);
