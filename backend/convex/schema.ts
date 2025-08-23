import { defineSchema, defineTable } from "convex/server";
import { v } from "convex/values";

export default defineSchema({
    videos: defineTable({
        filename: v.string(),
        originalPath: v.string(),
        duration: v.number(),
        thumbnail: v.optional(v.string()),
        status: v.union(v.literal("uploading"), v.literal("processing"), v.literal("ready"), v.literal("error")),
        metadata: v.optional(v.object({
            resolution: v.string(),
            framerate: v.number(),
            bitrate: v.number(),
            codec: v.string(),
        })),
        createdAt: v.number(),
        updatedAt: v.number(),
    }),

    transcripts: defineTable({
        videoId: v.id("videos"),
        words: v.array(v.object({
            word: v.string(),
            start: v.number(),
            end: v.number(),
            confidence: v.number(),
        })),
        status: v.union(v.literal("pending"), v.literal("processing"), v.literal("complete"), v.literal("error")),
        language: v.optional(v.string()),
        createdAt: v.number(),
        updatedAt: v.number(),
    }),

    editActions: defineTable({
        videoId: v.id("videos"),
        actionType: v.union(
            v.literal("cut"),
            v.literal("trim"),
            v.literal("filler_removal"),
            v.literal("caption_add"),
            v.literal("caption_style"),
            v.literal("export")
        ),
        parameters: v.object({
            startTime: v.optional(v.number()),
            endTime: v.optional(v.number()),
            segments: v.optional(v.array(v.object({
                start: v.number(),
                end: v.number(),
            }))),
            style: v.optional(v.object({
                fontFamily: v.optional(v.string()),
                fontSize: v.optional(v.number()),
                color: v.optional(v.string()),
                position: v.optional(v.string()),
            })),
            exportFormat: v.optional(v.string()),
            targetDuration: v.optional(v.number()),
        }),
        status: v.union(v.literal("pending"), v.literal("processing"), v.literal("complete"), v.literal("error")),
        result: v.optional(v.object({
            outputPath: v.optional(v.string()),
            duration: v.optional(v.number()),
            message: v.optional(v.string()),
        })),
        createdAt: v.number(),
        completedAt: v.optional(v.number()),
    }),

    chatMessages: defineTable({
        videoId: v.optional(v.id("videos")),
        type: v.union(v.literal("user"), v.literal("assistant"), v.literal("system"), v.literal("error")),
        content: v.string(),
        command: v.optional(v.object({
            type: v.string(),
            parameters: v.any(),
            confidence: v.number(),
        })),
        result: v.optional(v.object({
            success: v.boolean(),
            message: v.string(),
            data: v.optional(v.any()),
        })),
        createdAt: v.number(),
    }),

    timestampMappings: defineTable({
        videoId: v.id("videos"),
        originalDuration: v.number(),
        currentDuration: v.number(),
        edits: v.array(v.object({
            actionType: v.string(),
            startTime: v.number(),
            endTime: v.number(),
            offsetChange: v.number(),
            appliedAt: v.number(),
        })),
        createdAt: v.number(),
        updatedAt: v.number(),
    }),

    exportJobs: defineTable({
        videoId: v.id("videos"),
        format: v.string(),
        settings: v.object({
            resolution: v.string(),
            aspectRatio: v.string(),
            maxDuration: v.optional(v.number()),
            quality: v.string(),
            captions: v.boolean(),
        }),
        status: v.union(v.literal("pending"), v.literal("processing"), v.literal("complete"), v.literal("error")),
        progress: v.number(),
        outputPath: v.optional(v.string()),
        error: v.optional(v.string()),
        createdAt: v.number(),
        completedAt: v.optional(v.number()),
    }),

    // Test table for testing Convex connectivity
    test_entries: defineTable({
        name: v.string(),
        data: v.string(),
        createdAt: v.string(),
    }),
});
