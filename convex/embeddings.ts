import { v } from "convex/values";
import { internalMutation, internalQuery, mutation, query } from "./_generated/server";

export const batchInsert = mutation({
    args: {
        videoId: v.id("videos"),
        chunks: v.array(v.object({
            chunkIndex: v.number(),
            text: v.string(),
            startTime: v.number(),
            endTime: v.number(),
            embedding: v.array(v.number()),
        })),
    },
    handler: async (ctx, args) => {
        await Promise.all(
            args.chunks.map(chunk =>
                ctx.db.insert("embeddings", {
                    videoId: args.videoId,
                    ...chunk,
                })
            )
        );
    },
});

export const search = query({
    args: {
        embedding: v.array(v.number()),
        videoId: v.optional(v.id("videos")),
        limit: v.optional(v.number()),
    },
    handler: async (ctx, args) => {
        let queryBuilder = ctx.db.query("embeddings");

        if (args.videoId) {
            queryBuilder = queryBuilder.withIndex("by_video", q => q.eq("videoId", args.videoId));
        }

        // Get all results for similarity calculation
        const results = await queryBuilder.collect();

        // Calculate cosine similarity for each result
        const scoredResults = results.map(chunk => ({
            ...chunk,
            similarity: cosineSimilarity(args.embedding, chunk.embedding),
        }));

        // Sort by similarity and return top results
        return scoredResults
            .sort((a, b) => b.similarity - a.similarity)
            .slice(0, args.limit || 10);
    },
});

export const getByVideo = query({
    args: { videoId: v.id("videos") },
    handler: async (ctx, args) => {
        return await ctx.db
            .query("embeddings")
            .withIndex("by_video", q => q.eq("videoId", args.videoId))
            .order("asc")
            .collect();
    },
});

// Utility function for cosine similarity
function cosineSimilarity(a: number[], b: number[]): number {
    if (a.length !== b.length) {
        throw new Error("Vectors must have the same length");
    }

    const dotProduct = a.reduce((sum, val, i) => sum + val * b[i], 0);
    const magnitudeA = Math.sqrt(a.reduce((sum, val) => sum + val * val, 0));
    const magnitudeB = Math.sqrt(b.reduce((sum, val) => sum + val * val, 0));

    if (magnitudeA === 0 || magnitudeB === 0) {
        return 0;
    }

    return dotProduct / (magnitudeA * magnitudeB);
}

// Internal functions for HTTP actions
export const batchInsertInternal = internalMutation({
    args: {
        videoId: v.id("videos"),
        chunks: v.array(v.object({
            chunkIndex: v.number(),
            text: v.string(),
            startTime: v.number(),
            endTime: v.number(),
            embedding: v.array(v.number()),
        })),
    },
    handler: async (ctx, args) => {
        await Promise.all(
            args.chunks.map(chunk =>
                ctx.db.insert("embeddings", {
                    videoId: args.videoId,
                    ...chunk,
                })
            )
        );
    },
});

export const searchInternal = internalQuery({
    args: {
        embedding: v.array(v.number()),
        videoId: v.optional(v.id("videos")),
        limit: v.optional(v.number()),
    },
    handler: async (ctx, args) => {
        let queryBuilder = ctx.db.query("embeddings");

        if (args.videoId) {
            queryBuilder = queryBuilder.withIndex("by_video", q => q.eq("videoId", args.videoId));
        }

        // Get all results for similarity calculation
        const results = await queryBuilder.collect();

        // Calculate cosine similarity for each result
        const scoredResults = results.map(chunk => ({
            ...chunk,
            similarity: cosineSimilarity(args.embedding, chunk.embedding),
        }));

        // Sort by similarity and return top results
        return scoredResults
            .sort((a, b) => b.similarity - a.similarity)
            .slice(0, args.limit || 10);
    },
});

export const getByVideoInternal = internalQuery({
    args: { videoId: v.id("videos") },
    handler: async (ctx, args) => {
        return await ctx.db
            .query("embeddings")
            .withIndex("by_video", q => q.eq("videoId", args.videoId))
            .order("asc")
            .collect();
    },
});
