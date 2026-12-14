# dwarfBoard viewer

Follow the [root setup](../README.md) to generate the local data before starting Vite. The client loads public/leaderboard.json as a season → league → UTC timestamps index. Each file under public/boards/ contains one UTC day of ordered frames. The first frame starts from an empty board, and later frames replace changed player IDs and optionally the entire rank order.

Run npm run build for TypeScript checks and the production bundle. Generated files are ignored by Git.
