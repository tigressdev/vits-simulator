// Railway's current format (Infrastructure as Code). Nothing happens until somebody runs `railway config apply`.
// GAME_KEY is written by hand in the dashboard and never here. Guide: docs/v05/DEPLOY_RAILWAY.md
import { defineRailway, preserve, project, service, volume } from "railway/iac";

export default defineRailway(() => {
  const saves = volume("saves", { region: "us-west2", sizeMB: 1024 });
  const game = service("port-lune", {
    build: { builder: "DOCKERFILE", dockerfilePath: "Dockerfile" },
    healthcheck: "/health",
    healthcheckTimeout: 60,
    replicas: 1,
    volumeMounts: { "/var/data": saves },
    env: { SAVE_DIR: "/var/data", AUTHOR_LAB: "on", GAME_KEY: preserve() },
  });
  return project("port-lune", { resources: [game, saves] });
});
