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

    compilations: defineTable({
        originalVideoId: v.id("videos"),
        query: v.string(),
        filename: v.string(),
        filePath: v.string(),
        url: v.string(),
        duration: v.number(),
        totalSegments: v.number(),
        averageSimilarity: v.number(),
        createdAt: v.number(),
        storageId: v.optional(v.string()),
        segments: v.array(v.object({
            startTime: v.number(),
            endTime: v.number(),
            text: v.string(),
            similarity: v.number()
        }))
    }).index("by_original_video", ["originalVideoId"])
        .index("by_created_at", ["createdAt"]),

    files: defineTable({
        storageId: v.string(),
        fileName: v.string(),
        fileType: v.string(),
        fileSize: v.number(),
        videoId: v.optional(v.id("videos")),
        compilationId: v.optional(v.id("compilations")),
        metadata: v.optional(v.any()),
        uploadedAt: v.number(),
    }).index("by_compilation", ["compilationId"])
        .index("by_video", ["videoId"])
        .index("by_upload_date", ["uploadedAt"]),
});
