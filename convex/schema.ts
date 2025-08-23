import { defineSchema, defineTable } from "convex/server";
import { v } from "convex/values";

export default defineSchema({
    videos: defineTable({
        filename: v.string(),
        uploadedAt: v.number(),
        status: v.union(
            v.literal("processing"),
            v.literal("completed"),
            v.literal("failed")
        ),
        duration: v.optional(v.number()),
        language: v.optional(v.string()),
    }),

    transcripts: defineTable({
        videoId: v.id("videos"),
        word: v.string(),
        start: v.number(),
        end: v.number(),
        confidence: v.optional(v.number()),
    }).index("by_video", ["videoId"]),

    embeddings: defineTable({
        videoId: v.id("videos"),
        chunkIndex: v.number(),
        text: v.string(),
        startTime: v.number(),
        endTime: v.number(),
        embedding: v.array(v.number()), // 384 dims for all-MiniLM-L6-v2
    }).index("by_video", ["videoId"])
        .vectorIndex("by_embedding", {
            vectorField: "embedding",
            dimensions: 384
        }),
});
