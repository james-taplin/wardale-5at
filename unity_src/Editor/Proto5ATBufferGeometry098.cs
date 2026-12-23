// Remove only the baked buffer assemblies from the authored chassis/tender mesh.
// The caller supplies the normal exterior prefab after UV2 and persists the
// returned transient mesh clones. Native template buffers provide the hardware.
using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using UnityEngine;
using Object = UnityEngine.Object;

public static partial class Proto5ATBuild
{
    sealed class BufferTriangle098
    {
        public int Submesh, Offset;
        public int A, B, C;
    }

    sealed class BufferIsland098
    {
        public readonly List<BufferTriangle098> Triangles = new List<BufferTriangle098>();
        public readonly HashSet<int> Vertices = new HashSet<int>();
    }

    sealed class BufferMeshPlan098
    {
        public MeshFilter Filter;
        public MeshCollider Collider;
        public Mesh Source;
        public int Lod;
        public int[][] Indices;
        public int[] BaseVertices;
        public bool[][] Remove;
        public int Removed;
    }

    // Deliberately changes triangle index lists only. Instantiate preserves the
    // complete vertex arrays, UV0..7, normals, tangents, colours and other mesh
    // channels. Remaining triangle order, submeshes and base vertices survive.
    static string StripBakedBuffers098(GameObject root, bool tender)
    {
        if (!root) throw new ArgumentNullException(nameof(root));
        string partName = tender ? "tender_body" : "chassis_R";
        var parts = root.GetComponentsInChildren<Transform>(true).Where(t => t.name == partName).ToArray();
        if (parts.Length != 1)
            throw new InvalidOperationException("Buffer stripping expects one authored " + partName + ", found " + parts.Length);

        var report = new StringBuilder();
        report.AppendLine((tender ? "Tender rear" : "Locomotive front") + ": baked buffer geometry only; root-local metres");
        var plans = new List<BufferMeshPlan098>();
        var removedByLodAndSide = new int[3, 2];
        var seenLods = new bool[3];
        foreach (var filter in parts[0].GetComponentsInChildren<MeshFilter>(true))
        {
            if (!filter.sharedMesh) throw new InvalidOperationException("Missing authored buffer-source mesh: " + filter.name);
            int lod = 0;
            for (var t = filter.transform; t && t != parts[0]; t = t.parent)
            {
                if (t.name == "Visual LOD1") lod = 1;
                if (t.name == "Visual LOD2") lod = 2;
            }
            seenLods[lod] = true;
            var plan = PlanBakedBufferRemoval098(root, filter.transform, filter.sharedMesh, lod, tender, report, removedByLodAndSide);
            plan.Filter = filter;
            if (plan.Removed > 0) plans.Add(plan);
        }
        // Validate the whole selection before swapping any mesh. A changed part
        // layout must not silently retain a rigid head or erase adjacent framing.
        for (int lod = 0; lod < 3; lod++)
            if (!seenLods[lod] || removedByLodAndSide[lod, 0] == 0 || removedByLodAndSide[lod, 1] == 0)
                throw new InvalidOperationException("Buffer stripping did not identify a complete pair at LOD" + lod + "; no mesh changed");
        foreach (var plan in plans)
        {
            plan.Filter.sharedMesh = CloneBufferPlan098(plan);
        }
        report.AppendLine("Removed " + plans.Sum(p => p.Removed) + " baked buffer triangles from " + plans.Count +
            " mesh holders; all vertex channels and remaining triangle order retained; beam, drawbar and running gear excluded.");
        return report.ToString();
    }

    // Walkable/item copies were generated from the authored tender mesh before
    // visual LODs and UV2. Trim their own geometry rather than substituting a
    // render mesh, which could alter unrelated collision surfaces.
    static string StripBakedBufferColliders098(GameObject root, bool tender)
    {
        if (!root) throw new ArgumentNullException(nameof(root));
        var report = new StringBuilder();
        var plans = new List<BufferMeshPlan098>();
        var targets = new HashSet<MeshCollider>();
        if (tender)
        {
            foreach (string branch in new[] { "[walkable]", "[items]" })
            {
                string path = "[colliders]/" + branch + "/mc_tender_body";
                var holder = root.transform.Find(path);
                var collider = holder ? holder.GetComponent<MeshCollider>() : null;
                if (!collider || !collider.sharedMesh)
                    throw new InvalidOperationException("Missing tender buffer collision-source mesh: " + path);
                targets.Add(collider);
                var counts = new int[3, 2];
                report.AppendLine("Tender baked buffer collision clearance: " + path);
                var plan = PlanBakedBufferRemoval098(root, collider.transform, collider.sharedMesh, 0, true, report, counts);
                plan.Collider = collider;
                if (counts[0, 0] == 0 || counts[0, 1] == 0)
                    throw new InvalidOperationException("Collider buffer stripping did not identify a complete pair: " + path + "; no collider mesh changed");
                plans.Add(plan);
            }
        }
        // Report other mesh colliders with vertices protruding into the buffer
        // volumes, but do not change an unrequested collision surface.
        foreach (var collider in root.GetComponentsInChildren<MeshCollider>(true).Where(c => c.sharedMesh && !targets.Contains(c)))
        {
            var mesh = collider.sharedMesh;
            var points = mesh.vertices.Select(v => root.transform.InverseTransformPoint(collider.transform.TransformPoint(v))).ToArray();
            var indexed = new HashSet<int>();
            for (int sub = 0; sub < mesh.subMeshCount; sub++)
                foreach (int index in mesh.GetIndices(sub, true)) indexed.Add(index);
            int protrusions = indexed.Count(i => InBakedBufferVolume098(points[i], tender, -1, true) || InBakedBufferVolume098(points[i], tender, 1, true));
            if (protrusions > 0)
            {
                string path = collider.name;
                for (var t = collider.transform.parent; t && t != root.transform; t = t.parent) path = t.name + "/" + path;
                report.AppendLine("REVIEW other mesh collider " + path + ": " + protrusions + " indexed vertices enter the buffer volume; left unchanged");
            }
        }
        foreach (var plan in plans) plan.Collider.sharedMesh = CloneBufferPlan098(plan);
        report.AppendLine(tender
            ? "Trimmed exactly two tender collision meshes; removed " + plans.Sum(p => p.Removed) + " buffer triangles total. Collider transforms/settings, vertex channels and all other indexed surfaces retained."
            : "Locomotive chassis_R has no authored walkable/item collider copy; no collider mesh changed.");
        return report.ToString();
    }

    static BufferMeshPlan098 PlanBakedBufferRemoval098(GameObject root, Transform meshTransform, Mesh source,
        int lod, bool tender, StringBuilder report, int[,] removedByLodAndSide)
    {
        var vertices = source.vertices;
        var rootVertices = vertices.Select(v => root.transform.InverseTransformPoint(meshTransform.TransformPoint(v))).ToArray();
        var parent = Enumerable.Range(0, vertices.Length).ToArray();
        var welded = new Dictionary<Vector3Int, int>();
        var visited = new bool[vertices.Length];
        var triangles = new List<BufferTriangle098>();
        var plan = new BufferMeshPlan098 {
            Source = source, Lod = lod,
            Indices = new int[source.subMeshCount][], BaseVertices = new int[source.subMeshCount],
            Remove = new bool[source.subMeshCount][]
        };
        Func<int, int> find = null;
        find = i => {
            while (parent[i] != i) { parent[i] = parent[parent[i]]; i = parent[i]; }
            return i;
        };
        Action<int, int> union = (a, b) => parent[find(a)] = find(b);
        Action<int> weld = i => {
            if (visited[i]) return;
            visited[i] = true;
            Vector3 p = rootVertices[i];
            var key = new Vector3Int(Mathf.RoundToInt(p.x * 100000), Mathf.RoundToInt(p.y * 100000), Mathf.RoundToInt(p.z * 100000));
            if (welded.TryGetValue(key, out int other)) union(i, other);
            else welded.Add(key, i);
        };
        for (int sub = 0; sub < source.subMeshCount; sub++)
        {
            if (source.GetTopology(sub) != MeshTopology.Triangles)
                throw new InvalidOperationException("Non-triangle authored buffer-source submesh: " + source.name);
            var indices = source.GetIndices(sub, false);
            int baseVertex = checked((int)source.GetBaseVertex(sub));
            if (indices.Length % 3 != 0) throw new InvalidOperationException("Incomplete triangle: " + source.name);
            plan.Indices[sub] = indices;
            plan.BaseVertices[sub] = baseVertex;
            plan.Remove[sub] = new bool[indices.Length / 3];
            for (int offset = 0; offset < indices.Length; offset += 3)
            {
                int a = indices[offset] + baseVertex, b = indices[offset + 1] + baseVertex, c = indices[offset + 2] + baseVertex;
                weld(a); weld(b); weld(c); union(a, b); union(a, c);
                triangles.Add(new BufferTriangle098 { Submesh = sub, Offset = offset, A = a, B = b, C = c });
            }
        }
        var islands = new Dictionary<int, BufferIsland098>();
        foreach (var triangle in triangles)
        {
            int key = find(triangle.A);
            if (!islands.TryGetValue(key, out var island)) islands.Add(key, island = new BufferIsland098());
            island.Triangles.Add(triangle);
            island.Vertices.Add(triangle.A); island.Vertices.Add(triangle.B); island.Vertices.Add(triangle.C);
        }
        foreach (var island in islands.Values)
        {
            var points = island.Vertices.Select(i => rootVertices[i]).ToArray();
            int[] sides = new[] { -1, 1 }.Where(side => points.Any(p => InBakedBufferVolume098(p, tender, side, true))).ToArray();
            if (sides.Length == 0) continue;
            if (sides.Length != 1 || points.Any(p => !InBakedBufferVolume098(p, tender, sides[0], false)))
                throw new InvalidOperationException("Buffer candidate crosses its protected volume; no mesh changed: " + source.name + " " + BufferBounds098(points));
            foreach (var triangle in island.Triangles) plan.Remove[triangle.Submesh][triangle.Offset / 3] = true;
            int count = island.Triangles.Count;
            plan.Removed += count;
            removedByLodAndSide[lod, sides[0] < 0 ? 0 : 1] += count;
            report.AppendLine("LOD" + lod + " " + (sides[0] < 0 ? "left" : "right") + " " + source.name +
                ": remove " + count + " triangles; " + BufferBounds098(points));
        }
        return plan;
    }

    static Mesh CloneBufferPlan098(BufferMeshPlan098 plan)
    {
        var clone = Object.Instantiate(plan.Source);
        clone.name = plan.Source.name + "_buffers098";
        for (int sub = 0; sub < plan.Indices.Length; sub++)
        {
            var keep = new List<int>(plan.Indices[sub].Length);
            for (int triangle = 0; triangle < plan.Remove[sub].Length; triangle++)
                if (!plan.Remove[sub][triangle])
                    for (int corner = 0; corner < 3; corner++) keep.Add(plan.Indices[sub][triangle * 3 + corner]);
            clone.SetIndices(keep.ToArray(), MeshTopology.Triangles, sub, false, plan.BaseVertices[sub]);
        }
        return clone;
    }

    static bool InBakedBufferVolume098(Vector3 p, bool tender, int side, bool core)
    {
        float x = p.x * side;
        // The fixed beam touches the back plane of each assembly. Only points
        // beyond that plane nominate an island; the enclosing volume then checks
        // every vertex, including the buffer's own attachment-plane vertices.
        float depth = tender ? -p.z : p.z;
        float back = tender ? 4.8755f : 6.7f;
        float front = tender ? 5.4255f : 7.25f;
        return x >= .600f && x <= 1.130f && p.y >= .750f && p.y <= 1.270f &&
            depth >= back + (core ? .002f : -.001f) && depth <= front + .001f;
    }

    static string BufferBounds098(IEnumerable<Vector3> points)
    {
        var p = points.ToArray();
        return "bounds min(" + p.Min(v => v.x).ToString("F5") + "," + p.Min(v => v.y).ToString("F5") + "," + p.Min(v => v.z).ToString("F5") +
            ") max(" + p.Max(v => v.x).ToString("F5") + "," + p.Max(v => v.y).ToString("F5") + "," + p.Max(v => v.z).ToString("F5") + ")";
    }
}
