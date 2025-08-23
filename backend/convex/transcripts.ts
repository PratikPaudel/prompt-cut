import { v } from "convex/values";
import { mutation, query } from "./_generated/server";

export const create = mutation({
    args: {
        videoId: v.id("videos"),
        words: v.array(v.object({
            word: v.string(),
            start: v.number(),
            end: v.number(),
            confidence: v.number(),
        })),
        language: v.optional(v.string()),
    },
    handler: async (ctx, args) => {
        const transcriptId = await ctx.db.insert("transcripts", {
            videoId: args.videoId,
            words: args.words,
            status: "complete",
            language: args.language,
            createdAt: Date.now(),
            updatedAt: Date.now(),
        });
        return transcriptId;
    },
});

export const getByVideo = query({
    args: { videoId: v.id("videos") },
    handler: async (ctx, args) => {
        return await ctx.db
            .query("transcripts")
            .withIndex("by_video", (q) => q.eq("videoId", args.videoId))
            .first();
    },
});

export const updateStatus = mutation({
    args: {
        id: v.id("transcripts"),
        status: v.union(
            v.literal("pending"),
            v.literal("processing"),
            v.literal("complete"),
            v.literal("error")
        ),
    },
    handler: async (ctx, args) => {
        await ctx.db.patch(args.id, {
            status: args.status,
            updatedAt: Date.now(),
        });
    },
});

export const searchWords = query({
    args: {
        videoId: v.id("videos"),
        query: v.string(),
        startTime: v.optional(v.number()),
        endTime: v.optional(v.number()),
    },
    handler: async (ctx, args) => {
        const transcript = await ctx.db
            .query("transcripts")
            .withIndex("by_video", (q) => q.eq("videoId", args.videoId))
            .first();

        if (!transcript) return [];

        let words = transcript.words;

        // Filter by time range if provided
        if (args.startTime !== undefined || args.endTime !== undefined) {
            words = words.filter(word => {
                const inStartRange = args.startTime === undefined || word.start >= args.startTime;
                const inEndRange = args.endTime === undefined || word.end <= args.endTime;
                return inStartRange && inEndRange;
            });
        }

        // Simple text search (can be enhanced with semantic search)
        const queryLower = args.query.toLowerCase();
        return words.filter(word =>
            word.word.toLowerCase().includes(queryLower)
        );
    },
});

export const getWordsInRange = query({
    args: {
        videoId: v.id("videos"),
        startTime: v.number(),
        endTime: v.number(),
    },
    handler: async (ctx, args) => {
        const transcript = await ctx.db
            .query("transcripts")
            .withIndex("by_video", (q) => q.eq("videoId", args.videoId))
            .first();

        if (!transcript) return [];

        return transcript.words.filter(word =>
            word.start >= args.startTime && word.end <= args.endTime
        );
    },
});
