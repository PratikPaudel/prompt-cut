import { v } from "convex/values";
import { internalMutation, internalQuery, mutation, query } from "./_generated/server";

export const create = mutation({
    args: {
        filename: v.string(),
        status: v.literal("processing"),
    },
    handler: async (ctx, args) => {
        return await ctx.db.insert("videos", {
            ...args,
            uploadedAt: Date.now(),
        });
    },
});

export const updateStatus = mutation({
    args: {
        videoId: v.id("videos"),
        status: v.union(v.literal("completed"), v.literal("failed")),
        duration: v.optional(v.number()),
        language: v.optional(v.string()),
    },
    handler: async (ctx, args) => {
        await ctx.db.patch(args.videoId, {
            status: args.status,
            duration: args.duration,
            language: args.language,
        });
    },
});

export const get = query({
    args: { videoId: v.id("videos") },
    handler: async (ctx, args) => {
        return await ctx.db.get(args.videoId);
    },
});

export const list = query({
    args: {},
    handler: async (ctx) => {
        return await ctx.db.query("videos").order("desc").collect();
    },
});

// Internal functions for HTTP actions
export const createInternal = internalMutation({
    args: {
        filename: v.string(),
        status: v.literal("processing"),
    },
    handler: async (ctx, args) => {
        return await ctx.db.insert("videos", {
            ...args,
            uploadedAt: Date.now(),
        });
    },
});

export const updateStatusInternal = internalMutation({
    args: {
        videoId: v.id("videos"),
        status: v.union(v.literal("completed"), v.literal("failed")),
        duration: v.optional(v.number()),
        language: v.optional(v.string()),
    },
    handler: async (ctx, args) => {
        await ctx.db.patch(args.videoId, {
            status: args.status,
            duration: args.duration,
            language: args.language,
        });
    },
});

export const getInternal = internalQuery({
    args: { videoId: v.id("videos") },
    handler: async (ctx, args) => {
        return await ctx.db.get(args.videoId);
    },
});

export const listInternal = internalQuery({
    args: {},
    handler: async (ctx) => {
        return await ctx.db.query("videos").order("desc").collect();
    },
});

export const clearAll = mutation({
    args: {},
    handler: async (ctx) => {
        const videos = await ctx.db.query("videos").collect();
        for (const video of videos) {
            await ctx.db.delete(video._id);
        }
        return { deleted: videos.length };
    },
});
