import { v } from "convex/values";
import { mutation, query } from "./_generated/server";

export const create = mutation({
    args: {
        filename: v.string(),
        originalPath: v.string(),
        duration: v.number(),
        metadata: v.optional(v.object({
            resolution: v.string(),
            framerate: v.number(),
            bitrate: v.number(),
            codec: v.string(),
        })),
    },
    handler: async (ctx, args) => {
        const videoId = await ctx.db.insert("videos", {
            filename: args.filename,
            originalPath: args.originalPath,
            duration: args.duration,
            status: "uploading",
            metadata: args.metadata,
            createdAt: Date.now(),
            updatedAt: Date.now(),
        });
        return videoId;
    },
});

export const get = query({
    args: { id: v.id("videos") },
    handler: async (ctx, args) => {
        return await ctx.db.get(args.id);
    },
});

export const list = query({
    args: {},
    handler: async (ctx) => {
        return await ctx.db
            .query("videos")
            .order("desc")
            .collect();
    },
});

export const updateStatus = mutation({
    args: {
        id: v.id("videos"),
        status: v.union(
            v.literal("uploading"),
            v.literal("processing"),
            v.literal("ready"),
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

export const updateMetadata = mutation({
    args: {
        id: v.id("videos"),
        metadata: v.object({
            resolution: v.string(),
            framerate: v.number(),
            bitrate: v.number(),
            codec: v.string(),
        }),
        thumbnail: v.optional(v.string()),
    },
    handler: async (ctx, args) => {
        await ctx.db.patch(args.id, {
            metadata: args.metadata,
            thumbnail: args.thumbnail,
            updatedAt: Date.now(),
        });
    },
});

export const deleteVideo = mutation({
    args: { id: v.id("videos") },
    handler: async (ctx, args) => {
        // Delete related data first
        const transcripts = await ctx.db
            .query("transcripts")
            .withIndex("by_video", (q) => q.eq("videoId", args.id))
            .collect();

        for (const transcript of transcripts) {
            await ctx.db.delete(transcript._id);
        }

        const editActions = await ctx.db
            .query("editActions")
            .withIndex("by_video", (q) => q.eq("videoId", args.id))
            .collect();

        for (const action of editActions) {
            await ctx.db.delete(action._id);
        }

        // Delete the video
        await ctx.db.delete(args.id);
    },
});
