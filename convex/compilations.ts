import { v } from "convex/values";
import { mutation, query, internalMutation, internalQuery } from "./_generated/server";

// Create a new compilation record
export const create = mutation({
    args: {
        originalVideoId: v.id("videos"),
        query: v.string(),
        filename: v.string(),
        filePath: v.string(),
        url: v.string(),
        duration: v.number(),
        totalSegments: v.number(),
        averageSimilarity: v.number(),
        storageId: v.optional(v.string()),
        segments: v.array(v.object({
            startTime: v.number(),
            endTime: v.number(),
            text: v.string(),
            similarity: v.number()
        }))
    },
    handler: async (ctx, args) => {
        const compilationId = await ctx.db.insert("compilations", {
            ...args,
            createdAt: Date.now()
        });
        return compilationId;
    },
});

// Get compilation by ID
export const get = query({
    args: { compilationId: v.id("compilations") },
    handler: async (ctx, args) => {
        return await ctx.db.get(args.compilationId);
    },
});

// List all compilations
export const list = query({
    handler: async (ctx) => {
        return await ctx.db
            .query("compilations")
            .withIndex("by_created_at")
            .order("desc")
            .collect();
    },
});

// List compilations for a specific video
export const listByVideo = query({
    args: { videoId: v.id("videos") },
    handler: async (ctx, args) => {
        return await ctx.db
            .query("compilations")
            .withIndex("by_original_video", (q) => q.eq("originalVideoId", args.videoId))
            .order("desc")
            .collect();
    },
});

// Delete a compilation
export const deleteCompilation = mutation({
    args: { compilationId: v.id("compilations") },
    handler: async (ctx, args) => {
        await ctx.db.delete(args.compilationId);
    },
});

// Get recent compilations (for history view)
export const getRecent = query({
    args: { limit: v.optional(v.number()) },
    handler: async (ctx, args) => {
        const limit = args.limit ?? 20;
        return await ctx.db
            .query("compilations")
            .withIndex("by_created_at")
            .order("desc")
            .take(limit);
    },
});

// Internal versions for HTTP endpoints
export const createInternal = internalMutation({
    args: {
        originalVideoId: v.id("videos"),
        query: v.string(),
        filename: v.string(),
        filePath: v.string(),
        url: v.string(),
        duration: v.number(),
        totalSegments: v.number(),
        averageSimilarity: v.number(),
        storageId: v.optional(v.string()),
        segments: v.array(v.object({
            startTime: v.number(),
            endTime: v.number(),
            text: v.string(),
            similarity: v.number()
        }))
    },
    handler: async (ctx, args) => {
        const compilationId = await ctx.db.insert("compilations", {
            ...args,
            createdAt: Date.now()
        });
        return compilationId;
    },
});

export const getInternal = internalQuery({
    args: { compilationId: v.id("compilations") },
    handler: async (ctx, args) => {
        return await ctx.db.get(args.compilationId);
    },
});

export const listInternal = internalQuery({
    handler: async (ctx) => {
        return await ctx.db
            .query("compilations")
            .withIndex("by_created_at")
            .order("desc")
            .collect();
    },
});

export const listByVideoInternal = internalQuery({
    args: { videoId: v.id("videos") },
    handler: async (ctx, args) => {
        return await ctx.db
            .query("compilations")
            .withIndex("by_original_video", (q) => q.eq("originalVideoId", args.videoId))
            .order("desc")
            .collect();
    },
});

export const getRecentInternal = internalQuery({
    args: { limit: v.optional(v.number()) },
    handler: async (ctx, args) => {
        const limit = args.limit ?? 20;
        return await ctx.db
            .query("compilations")
            .withIndex("by_created_at")
            .order("desc")
            .take(limit);
    },
});
