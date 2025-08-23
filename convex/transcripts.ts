import { v } from "convex/values";
import { internalMutation, internalQuery, mutation, query } from "./_generated/server";

export const batchInsert = mutation({
    args: {
        videoId: v.id("videos"),
        words: v.array(v.object({
            word: v.string(),
            start: v.number(),
            end: v.number(),
            confidence: v.optional(v.number()),
        })),
    },
    handler: async (ctx, args) => {
        // Insert in batches to avoid size limits
        const batchSize = 100;
        for (let i = 0; i < args.words.length; i += batchSize) {
            const batch = args.words.slice(i, i + batchSize);
            await Promise.all(
                batch.map(word =>
                    ctx.db.insert("transcripts", {
                        videoId: args.videoId,
                        ...word,
                    })
                )
            );
        }
    },
});

export const getByVideo = query({
    args: { videoId: v.id("videos") },
    handler: async (ctx, args) => {
        return await ctx.db
            .query("transcripts")
            .withIndex("by_video", q => q.eq("videoId", args.videoId))
            .order("asc")
            .collect();
    },
});

export const getSegment = query({
    args: {
        videoId: v.id("videos"),
        startTime: v.number(),
        endTime: v.number()
    },
    handler: async (ctx, args) => {
        const words = await ctx.db
            .query("transcripts")
            .withIndex("by_video", q => q.eq("videoId", args.videoId))
            .filter(q =>
                q.and(
                    q.gte(q.field("start"), args.startTime),
                    q.lte(q.field("end"), args.endTime)
                )
            )
            .collect();

        return words.map(w => w.word).join(" ");
    },
});

// Internal functions for HTTP actions
export const batchInsertInternal = internalMutation({
    args: {
        videoId: v.id("videos"),
        words: v.array(v.object({
            word: v.string(),
            start: v.number(),
            end: v.number(),
            confidence: v.optional(v.number()),
        })),
    },
    handler: async (ctx, args) => {
        // Insert in batches to avoid size limits
        const batchSize = 100;
        for (let i = 0; i < args.words.length; i += batchSize) {
            const batch = args.words.slice(i, i + batchSize);
            await Promise.all(
                batch.map(word =>
                    ctx.db.insert("transcripts", {
                        videoId: args.videoId,
                        ...word,
                    })
                )
            );
        }
    },
});

export const getByVideoInternal = internalQuery({
    args: { videoId: v.id("videos") },
    handler: async (ctx, args) => {
        return await ctx.db
            .query("transcripts")
            .withIndex("by_video", q => q.eq("videoId", args.videoId))
            .order("asc")
            .collect();
    },
});

export const getSegmentInternal = internalQuery({
    args: {
        videoId: v.id("videos"),
        startTime: v.number(),
        endTime: v.number()
    },
    handler: async (ctx, args) => {
        const words = await ctx.db
            .query("transcripts")
            .withIndex("by_video", q => q.eq("videoId", args.videoId))
            .filter(q =>
                q.and(
                    q.gte(q.field("start"), args.startTime),
                    q.lte(q.field("end"), args.endTime)
                )
            )
            .collect();

        return words.map(w => w.word).join(" ");
    },
});
