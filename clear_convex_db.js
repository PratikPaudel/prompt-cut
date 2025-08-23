// Clear all Convex database tables
import { ConvexHttpClient } from "convex/browser";

const client = new ConvexHttpClient(process.env.NEXT_PUBLIC_CONVEX_URL || "https://dapper-crane-158.convex.cloud");

async function clearDatabase() {
    try {
        console.log("Clearing Convex database...");

        // Clear embeddings
        const embeddings = await client.query("embeddings:list");
        for (const embedding of embeddings) {
            await client.mutation("embeddings:remove", { id: embedding._id });
        }
        console.log(`Cleared ${embeddings.length} embeddings`);

        // Clear transcripts  
        const transcripts = await client.query("transcripts:list");
        for (const transcript of transcripts) {
            await client.mutation("transcripts:remove", { id: transcript._id });
        }
        console.log(`Cleared ${transcripts.length} transcripts`);

        // Clear videos
        const videos = await client.query("videos:list");
        for (const video of videos) {
            await client.mutation("videos:remove", { id: video._id });
        }
        console.log(`Cleared ${videos.length} videos`);

        console.log("Database cleared successfully!");
    } catch (error) {
        console.error("Error clearing database:", error);
    }
}

clearDatabase();
