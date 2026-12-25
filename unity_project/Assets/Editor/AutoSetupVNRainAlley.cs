using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

/// <summary>
/// Automatically configures PBR textures, creates all wet Vietnamese alley materials,
/// builds Assets/Scenes/VNRainAlley.unity with playable First-Person Controller,
/// interactive door & cafe lights, real-time light drizzle ParticleSystem, 3D rain audio,
/// and Reflection Probes the first time this Unity project is opened!
/// Works on Unity 2021.3 / 2022.3 LTS / Unity 6 (Built-in Standard & URP).
/// </summary>
[InitializeOnLoad]
public static class AutoSetupVNRainAlley
{
    private const string ScenePath = "Assets/Scenes/VNRainAlley.unity";
    private const string TexRoot = "Assets/VNRainAlley/Textures";
    private const string MeshRoot = "Assets/VNRainAlley/Meshes";
    private const string MatRoot = "Assets/VNRainAlley/Materials";
    private const string AudioRoot = "Assets/VNRainAlley/Audio";

    static AutoSetupVNRainAlley()
    {
        EditorApplication.delayCall += () =>
        {
            if (!File.Exists(ScenePath) && Directory.Exists(MeshRoot))
            {
                Debug.Log("[VNRainAlley] First open detected — auto-building playable Vietnamese Rainy Alley scene...");
                BuildScene();
            }
        };
    }

    [MenuItem("VN Rain Alley/Rebuild Scene Now")]
    public static void BuildScene()
    {
        EnsureFolder("Assets/Scenes");
        EnsureFolder(MatRoot);

        ConfigureTextures();
        var mats = BuildAllMaterials();
        AssembleLevel(mats);

        Debug.Log("================================================================");
        Debug.Log("[VNRainAlley] DONE! Press Play (Ctrl+P) to walk with WASD + Mouse!");
        Debug.Log("================================================================");
    }

    private static void EnsureFolder(string path)
    {
        if (AssetDatabase.IsValidFolder(path)) return;
        string parent = Path.GetDirectoryName(path).Replace("\\", "/");
        string name = Path.GetFileName(path);
        if (!AssetDatabase.IsValidFolder(parent)) EnsureFolder(parent);
        AssetDatabase.CreateFolder(parent, name);
    }

    private static void ConfigureTextures()
    {
        string[] guids = AssetDatabase.FindAssets("t:Texture2D", new[] { TexRoot });
        bool changed = false;
        foreach (string g in guids)
        {
            string p = AssetDatabase.GUIDToAssetPath(g);
            var ti = AssetImporter.GetAtPath(p) as TextureImporter;
            if (ti == null) continue;
            string low = Path.GetFileNameWithoutExtension(p).ToLowerInvariant();
            bool dirty = false;

            if (low.EndsWith("_nor_gl") || low.Contains("normal"))
            {
                if (ti.textureType != TextureImporterType.NormalMap)
                {
                    ti.textureType = TextureImporterType.NormalMap;
                    dirty = true;
                }
            }
            else if (p.EndsWith(".hdr", StringComparison.OrdinalIgnoreCase))
            {
                if (ti.textureShape != TextureImporterShape.TextureCube)
                {
                    ti.textureShape = TextureImporterShape.TextureCube;
                    dirty = true;
                }
            }
            if (ti.maxTextureSize > 2048)
            {
                ti.maxTextureSize = 2048;
                dirty = true;
            }
            if (dirty)
            {
                ti.SaveAndReimport();
                changed = true;
            }
        }
        if (changed) AssetDatabase.Refresh();
    }

    private static Texture2D LoadTex(string stem)
    {
        foreach (string ext in new[] { ".png", ".jpg", ".jpeg" })
        {
            var t = AssetDatabase.LoadAssetAtPath<Texture2D>($"{TexRoot}/{stem}{ext}");
            if (t != null) return t;
        }
        return null;
    }

    private static Shader GetLitShader(out bool isUrp)
    {
        Shader s = Shader.Find("Universal Render Pipeline/Lit");
        if (s != null) { isUrp = true; return s; }
        isUrp = false;
        return Shader.Find("Standard");
    }

    private static Material CreateMat(
        string name,
        Color color,
        float smoothness = 0.45f,
        float metallic = 0f,
        Texture2D albedo = null,
        Texture2D normal = null,
        float normalScale = 1.15f,
        Texture2D ao = null,
        Vector2? tiling = null,
        Texture2D emissiveTex = null,
        Color? emissiveCol = null,
        float emissiveStrength = 0f,
        bool transparent = false)
    {
        string path = $"{MatRoot}/{name}.mat";
        Shader sh = GetLitShader(out bool isUrp);
        Material m = AssetDatabase.LoadAssetAtPath<Material>(path);
        if (m == null)
        {
            m = new Material(sh);
            AssetDatabase.CreateAsset(m, path);
        }
        else
        {
            m.shader = sh;
        }

        string colProp = isUrp ? "_BaseColor" : "_Color";
        string mapProp = isUrp ? "_BaseMap" : "_MainTex";
        string smoothProp = isUrp ? "_Smoothness" : "_Glossiness";

        m.SetColor(colProp, color);
        if (albedo != null) m.SetTexture(mapProp, albedo);
        if (tiling.HasValue) m.SetTextureScale(mapProp, tiling.Value);

        m.SetFloat("_Metallic", metallic);
        m.SetFloat(smoothProp, smoothness);

        if (normal != null)
        {
            m.EnableKeyword("_NORMALMAP");
            m.SetTexture("_BumpMap", normal);
            m.SetFloat("_BumpScale", normalScale);
            if (tiling.HasValue) m.SetTextureScale("_BumpMap", tiling.Value);
        }

        if (ao != null)
        {
            m.SetTexture("_OcclusionMap", ao);
            m.SetFloat("_OcclusionStrength", 0.7f);
        }

        if (emissiveStrength > 0.001f && (emissiveTex != null || emissiveCol.HasValue))
        {
            m.EnableKeyword("_EMISSION");
            m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeEmissive;
            if (emissiveTex != null) m.SetTexture("_EmissionMap", emissiveTex);
            Color ec = emissiveCol ?? Color.white;
            m.SetColor("_EmissionColor", ec * emissiveStrength);
        }

        if (transparent)
        {
            if (isUrp)
            {
                m.SetFloat("_Surface", 1f);
                m.SetInt("_SrcBlend", (int)UnityEngine.Rendering.BlendMode.SrcAlpha);
                m.SetInt("_DstBlend", (int)UnityEngine.Rendering.BlendMode.OneMinusSrcAlpha);
                m.SetInt("_ZWrite", 0);
                m.renderQueue = 3000;
            }
            else
            {
                m.SetFloat("_Mode", 3f);
                m.SetInt("_SrcBlend", (int)UnityEngine.Rendering.BlendMode.SrcAlpha);
                m.SetInt("_DstBlend", (int)UnityEngine.Rendering.BlendMode.OneMinusSrcAlpha);
                m.SetInt("_ZWrite", 0);
                m.DisableKeyword("_ALPHATEST_ON");
                m.EnableKeyword("_ALPHABLEND_ON");
                m.DisableKeyword("_ALPHAPREMULTIPLY_ON");
                m.renderQueue = 3000;
            }
        }

        EditorUtility.SetDirty(m);
        return m;
    }

    private static Material PbrMat(string name, string id, Color tint, float smooth, float metallic = 0f, float tile = 1f, float norScale = 1.2f)
    {
        return CreateMat(
            name,
            tint,
            smoothness: smooth,
            metallic: metallic,
            albedo: LoadTex($"{id}_diff"),
            normal: LoadTex($"{id}_nor_gl"),
            normalScale: norScale,
            ao: LoadTex($"{id}_ao"),
            tiling: new Vector2(tile, tile)
        );
    }

    private static Dictionary<string, Material> BuildAllMaterials()
    {
        var d = new Dictionary<string, Material>();

        // Wet reflective alley road (high smoothness for crisp puddle reflections!)
        d["M_AlleyRoad_WetPuddles"] = CreateMat(
            "M_AlleyRoad_WetPuddles",
            new Color(0.42f, 0.44f, 0.48f, 1f),
            smoothness: 0.86f,
            metallic: 0.08f,
            albedo: LoadTex("asphalt_02_diff"),
            normal: LoadTex("asphalt_02_nor_gl"),
            normalScale: 0.75f,
            ao: LoadTex("asphalt_02_ao"),
            tiling: new Vector2(2.4f, 11.0f)
        );

        d["M_ConcreteCurb_Moss"] = PbrMat("M_ConcreteCurb_Moss", "concrete_moss", new Color(0.76f, 0.78f, 0.74f), 0.42f, 0f, 1.2f);
        d["M_ConcretePole"] = PbrMat("M_ConcretePole", "concrete_floor_damaged_01", new Color(0.68f, 0.69f, 0.67f), 0.36f, 0f, 1.5f);
        d["M_Wall_CafeYellow"] = PbrMat("M_Wall_CafeYellow", "beige_wall_001", new Color(0.86f, 0.72f, 0.44f), 0.24f, 0f, 0.65f, 1.35f);
        d["M_Wall_OldTeal"] = PbrMat("M_Wall_OldTeal", "blue_plaster_weathered", new Color(0.70f, 0.84f, 0.80f), 0.24f, 0f, 0.6f, 1.35f);
        d["M_Wall_DamagedBrickPlaster"] = PbrMat("M_Wall_DamagedBrickPlaster", "damaged_plaster", new Color(0.84f, 0.80f, 0.76f), 0.28f, 0f, 0.55f, 1.5f);
        d["M_Wall_DampGrey"] = PbrMat("M_Wall_DampGrey", "grey_plaster_02", new Color(0.74f, 0.75f, 0.73f), 0.26f, 0f, 0.6f, 1.35f);
        d["M_Wall_EndOchre"] = PbrMat("M_Wall_EndOchre", "beige_wall_001", new Color(0.84f, 0.66f, 0.36f), 0.24f, 0f, 0.6f, 1.35f);
        d["M_TinRoof_Rusty"] = PbrMat("M_TinRoof_Rusty", "rusty_corrugated_iron", Color.white, 0.64f, 0.72f, 0.9f);
        d["M_MetalShutter_Rust"] = PbrMat("M_MetalShutter_Rust", "rusted_shutter", new Color(0.72f, 0.80f, 0.86f), 0.48f, 0.65f, 0.8f);
        d["M_IronGate_GreenRust"] = PbrMat("M_IronGate_GreenRust", "green_metal_rust", Color.white, 0.50f, 0.62f, 1.4f);
        d["M_Wood_Weathered"] = PbrMat("M_Wood_Weathered", "wood_planks_dirt", new Color(0.68f, 0.54f, 0.40f), 0.34f, 0f, 1.2f);
        d["M_ClayRoofTiles"] = PbrMat("M_ClayRoofTiles", "clay_roof_tiles_02", Color.white, 0.52f, 0f, 1.2f);

        // Custom Vietnamese signage & tiles
        d["M_Sign_CafeLightbox"] = CreateMat("M_Sign_CafeLightbox", Color.white, 0.78f, 0f, LoadTex("sign_cafe_albedo"), emissiveTex: LoadTex("sign_cafe_emissive"), emissiveCol: Color.white, emissiveStrength: 1.85f);
        d["M_Sign_TapHoa"] = CreateMat("M_Sign_TapHoa", Color.white, 0.55f, 0.15f, LoadTex("sign_taphoa_albedo"));
        d["M_HousePlate_42_18"] = CreateMat("M_HousePlate_42_18", Color.white, 0.72f, 0.3f, LoadTex("house_plate_albedo"));
        d["M_PoleFlyer"] = CreateMat("M_PoleFlyer", Color.white, 0.22f, 0f, LoadTex("pole_flyer_albedo"));
        d["M_Tile_GachBong"] = CreateMat("M_Tile_GachBong", Color.white, 0.60f, 0f, LoadTex("gach_bong_albedo"), tiling: new Vector2(4.0f, 5.5f));
        d["M_VN_Calendar"] = CreateMat("M_VN_Calendar", Color.white, 0.30f, 0f, LoadTex("vn_calendar_albedo"));
        d["M_Cafe_MenuBoard"] = CreateMat("M_Cafe_MenuBoard", Color.white, 0.35f, 0f, LoadTex("cafe_menu_albedo"));
        d["M_VN_LicensePlate"] = CreateMat("M_VN_LicensePlate", Color.white, 0.72f, 0.25f, LoadTex("license_plate_vn"));
        d["M_Cafe_WainscotTile"] = CreateMat("M_Cafe_WainscotTile", Color.white, 0.75f, 0f, LoadTex("cafe_wainscot_tile"), tiling: new Vector2(3.5f, 1.4f));
        d["M_Window_InteriorWarm"] = CreateMat("M_Window_InteriorWarm", Color.white, 0.62f, 0f, LoadTex("window_curtain_warm"), emissiveTex: LoadTex("window_curtain_warm"), emissiveCol: Color.white, emissiveStrength: 1.9f);

        // Props & utilities
        d["M_Metal_DarkRusty"] = CreateMat("M_Metal_DarkRusty", new Color(0.11f, 0.12f, 0.13f), 0.55f, 0.82f);
        d["M_Metal_Chrome"] = CreateMat("M_Metal_Chrome", new Color(0.78f, 0.80f, 0.82f), 0.88f, 0.96f);
        d["M_PVC_Pipe"] = CreateMat("M_PVC_Pipe", new Color(0.64f, 0.66f, 0.65f), 0.58f);
        d["M_AC_Unit"] = CreateMat("M_AC_Unit", new Color(0.64f, 0.62f, 0.56f), 0.45f, 0.15f);
        d["M_Cable_Black"] = CreateMat("M_Cable_Black", new Color(0.04f, 0.04f, 0.045f), 0.65f, 0.05f);
        d["M_Plastic_RedStool"] = CreateMat("M_Plastic_RedStool", new Color(0.62f, 0.06f, 0.05f), 0.74f);
        d["M_Plastic_BlueStool"] = CreateMat("M_Plastic_BlueStool", new Color(0.06f, 0.22f, 0.54f), 0.74f);
        d["M_Moto_DarkRed"] = CreateMat("M_Moto_DarkRed", new Color(0.38f, 0.03f, 0.035f), 0.88f, 0.35f);
        d["M_Moto_CreamShield"] = CreateMat("M_Moto_CreamShield", new Color(0.78f, 0.77f, 0.72f), 0.78f);
        d["M_Moto_BlackSeat"] = CreateMat("M_Moto_BlackSeat", new Color(0.06f, 0.06f, 0.065f), 0.62f);
        d["M_Moto_TailRed"] = CreateMat("M_Moto_TailRed", new Color(0.68f, 0.03f, 0.03f), 0.86f, 0.1f);
        d["M_TerracottaPot"] = CreateMat("M_TerracottaPot", new Color(0.42f, 0.18f, 0.11f), 0.28f);
        d["M_Foliage_WetLeaf"] = CreateMat("M_Foliage_WetLeaf", new Color(0.08f, 0.22f, 0.06f), 0.70f);
        d["M_Bougainvillea_Pink"] = CreateMat("M_Bougainvillea_Pink", new Color(0.60f, 0.06f, 0.26f), 0.58f);
        d["M_Glass_Wet"] = CreateMat("M_Glass_Wet", new Color(0.86f, 0.92f, 0.95f, 0.34f), 0.92f, 0f, transparent: true);
        d["M_IcedCoffee"] = CreateMat("M_IcedCoffee", new Color(0.18f, 0.09f, 0.035f), 0.82f);
        d["M_WoodShutter_VN_Green"] = CreateMat("M_WoodShutter_VN_Green", new Color(0.09f, 0.28f, 0.18f), 0.38f);
        d["M_Lamp_WarmGlow"] = CreateMat("M_Lamp_WarmGlow", new Color(1f, 0.85f, 0.56f), 0.85f, emissiveCol: new Color(1f, 0.74f, 0.36f), emissiveStrength: 4.5f);
        d["M_Lamp_SodiumGlow"] = CreateMat("M_Lamp_SodiumGlow", new Color(1f, 0.78f, 0.42f), 0.85f, emissiveCol: new Color(1f, 0.68f, 0.28f), emissiveStrength: 6.0f);

        AssetDatabase.SaveAssets();
        return d;
    }

    private static GameObject SpawnMesh(string fbxName, Vector3 pos, Dictionary<string, Material> mats, bool addCollider)
    {
        var prefab = AssetDatabase.LoadAssetAtPath<GameObject>($"{MeshRoot}/{fbxName}.fbx");
        if (prefab == null)
        {
            Debug.LogWarning($"[VNRainAlley] Missing mesh: {fbxName}.fbx");
            return null;
        }
        GameObject go = (GameObject)PrefabUtility.InstantiatePrefab(prefab);
        go.name = fbxName;
        go.transform.position = pos;
        go.transform.rotation = Quaternion.identity;

        foreach (var mr in go.GetComponentsInChildren<MeshRenderer>())
        {
            var shared = mr.sharedMaterials;
            for (int i = 0; i < shared.Length; i++)
            {
                if (shared[i] == null) continue;
                string key = shared[i].name.Split('.')[0].Replace(" (Instance)", "");
                if (mats.TryGetValue(key, out Material m))
                    shared[i] = m;
            }
            mr.sharedMaterials = shared;

            if (addCollider && mr.GetComponent<Collider>() == null)
            {
                mr.gameObject.AddComponent<MeshCollider>();
            }
        }
        return go;
    }

    private static Light AddLight(string name, LightType type, Vector3 pos, Color col, float intensity, float range, Vector3? rot = null, float spotAngle = 115f)
    {
        var go = new GameObject(name);
        go.transform.position = pos;
        if (rot.HasValue) go.transform.eulerAngles = rot.Value;
        var l = go.AddComponent<Light>();
        l.type = type;
        l.color = col;
        l.intensity = intensity;
        l.range = range;
        l.shadows = (type == LightType.Spot || name.Contains("CafeInterior")) ? LightShadows.Soft : LightShadows.None;
        if (type == LightType.Spot) l.spotAngle = spotAngle;
        return l;
    }

    private static void AssembleLevel(Dictionary<string, Material> mats)
    {
        var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);

        // 1. Overcast Post-Rain Skybox & Cool Blue-Grey Atmosphere
        RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Trilight;
        RenderSettings.ambientSkyColor = new Color(0.28f, 0.36f, 0.48f);
        RenderSettings.ambientEquatorColor = new Color(0.18f, 0.22f, 0.28f);
        RenderSettings.ambientGroundColor = new Color(0.10f, 0.11f, 0.13f);
        RenderSettings.fog = true;
        RenderSettings.fogMode = FogMode.ExponentialSquared;
        RenderSettings.fogColor = new Color(0.12f, 0.16f, 0.23f);
        RenderSettings.fogDensity = 0.018f;

        var cubemap = AssetDatabase.LoadAssetAtPath<Cubemap>($"{TexRoot}/kloofendal_overcast_puresky_2k.hdr");
        if (cubemap != null)
        {
            Shader skySh = Shader.Find("Skybox/Cubemap");
            if (skySh != null)
            {
                Material skyMat = new Material(skySh);
                skyMat.SetTexture("_Tex", cubemap);
                skyMat.SetColor("_Tint", new Color(0.46f, 0.56f, 0.72f));
                skyMat.SetFloat("_Exposure", 0.75f);
                AssetDatabase.CreateAsset(skyMat, $"{MatRoot}/M_PostRainSky.mat");
                RenderSettings.skybox = skyMat;
            }
        }

        // 2. Spawn all Alley Meshes (Blender (x,y,z) -> Unity (x,z,y)!)
        SpawnMesh("SM_AlleyRoad_Wet", Vector3.zero, mats, addCollider: true);
        SpawnMesh("SM_AlleyCurbs_And_Floor", Vector3.zero, mats, addCollider: true);
        SpawnMesh("SM_AlleyBuildings_Main", Vector3.zero, mats, addCollider: true);
        SpawnMesh("SM_Interactive_CafeLightbox", Vector3.zero, mats, addCollider: false);
        SpawnMesh("SM_AlleyProps_StreetLife", Vector3.zero, mats, addCollider: true);
        SpawnMesh("SM_AlleyUtilities_PoleCables", Vector3.zero, mats, addCollider: false);
        GameObject endDoor = SpawnMesh("SM_Interactive_EndDoor", new Vector3(-0.61f, 0.14f, 16.50f), mats, addCollider: true);

        // 3. Practical Warm Alley Lights (Blender (bx, by, bz) -> Unity (bx, bz, by))
        var lCafeInt = AddLight("L_CafeInterior", LightType.Point, new Vector3(-2.85f, 2.32f, 3.30f), new Color(1f, 0.70f, 0.36f), 3.4f, 8.5f);
        var lCafeSign = AddLight("L_CafeSign_Glow", LightType.Point, new Vector3(-1.35f, 1.95f, 3.25f), new Color(1f, 0.78f, 0.44f), 2.1f, 6.5f);
        AddLight("L_StreetLamp_Sodium", LightType.Spot, new Vector3(0.60f, 5.52f, 7.35f), new Color(1f, 0.66f, 0.28f), 7.5f, 15.0f, new Vector3(84f, 0f, 0f), 118f);
        AddLight("L_TapHoa_Porch", LightType.Point, new Vector3(1.45f, 2.38f, 8.90f), new Color(1f, 0.74f, 0.40f), 2.4f, 7.0f);
        AddLight("L_EndHouse_Porch", LightType.Point, new Vector3(-0.15f, 2.46f, 15.95f), new Color(1f, 0.68f, 0.34f), 3.0f, 8.0f);
        AddLight("L_EndFoyer", LightType.Point, new Vector3(-0.15f, 2.30f, 17.60f), new Color(1f, 0.74f, 0.42f), 2.2f, 6.0f);

        // Subtle cool overhead skylight directional fill
        AddLight("L_OvercastSkyFill", LightType.Directional, Vector3.zero, new Color(0.62f, 0.74f, 0.94f), 0.38f, 50f, new Vector3(68f, -25f, 0f));

        // 4. Reflection Probes right over wet puddles (crisp puddle reflections on Intel Iris Xe!)
        foreach (var rpPos in new[] { new Vector3(0f, 1.3f, 2.8f), new Vector3(0f, 1.5f, 8.0f), new Vector3(0f, 1.4f, 14.2f) })
        {
            var rgo = new GameObject($"ReflectionProbe_{rpPos.z:0}");
            rgo.transform.position = rpPos;
            var rp = rgo.AddComponent<ReflectionProbe>();
            rp.mode = UnityEngine.Rendering.ReflectionProbeMode.Realtime;
            rp.refreshMode = UnityEngine.Rendering.ReflectionProbeRefreshMode.OnAwake;
            rp.resolution = 256;
            rp.size = new Vector3(5.5f, 7.5f, 8.5f);
            rp.boxProjection = true;
            rp.intensity = 1.15f;
        }

        // 5. Real-Time Light Drizzle ParticleSystem (mưa lác đác siêu nhẹ cho Iris Xe!)
        var rainGo = new GameObject("Alley_LightDrizzle_FX");
        rainGo.transform.position = new Vector3(0f, 6.2f, 7.2f);
        var ps = rainGo.AddComponent<ParticleSystem>();
        var main = ps.main;
        main.startLifetime = 0.85f;
        main.startSpeed = 10.5f;
        main.startSize = 0.016f;
        main.startColor = new Color(0.80f, 0.88f, 0.98f, 0.24f);
        main.maxParticles = 320;
        main.simulationSpace = ParticleSystemSimulationSpace.World;
        var em = ps.emission;
        em.rateOverTime = 240f;
        var shape = ps.shape;
        shape.shapeType = ParticleSystemShapeType.Box;
        shape.scale = new Vector3(3.6f, 0.2f, 16.5f);
        shape.rotation = new Vector3(90f, 0f, 3.5f);
        var pr = rainGo.GetComponent<ParticleSystemRenderer>();
        pr.renderMode = ParticleSystemRenderMode.Stretch;
        pr.lengthScale = 7.5f;
        pr.velocityScale = 0.04f;
        Shader partSh = Shader.Find("Particles/Standard Unlit") ?? Shader.Find("Universal Render Pipeline/Particles/Unlit") ?? Shader.Find("Legacy Shaders/Particles/Alpha Blended");
        if (partSh != null)
        {
            Material rMat = new Material(partSh);
            rMat.SetColor("_Color", new Color(0.82f, 0.90f, 1f, 0.26f));
            AssetDatabase.CreateAsset(rMat, $"{MatRoot}/M_DrizzleParticle.mat");
            pr.sharedMaterial = rMat;
        }

        // 6. 3D Looping Rain & Tin-Roof Audio
        var clipAlley = AssetDatabase.LoadAssetAtPath<AudioClip>($"{AudioRoot}/rain_drizzle_alley.wav");
        if (clipAlley != null)
        {
            var a1 = new GameObject("Audio_RainDrizzle_Alley");
            a1.transform.position = new Vector3(0f, 2.2f, 5.5f);
            var src = a1.AddComponent<AudioSource>();
            src.clip = clipAlley;
            src.loop = true;
            src.playOnAwake = true;
            src.volume = 0.55f;
            src.spatialBlend = 0.25f;
        }
        var clipTin = AssetDatabase.LoadAssetAtPath<AudioClip>($"{AudioRoot}/tin_roof_drips.wav");
        if (clipTin != null)
        {
            var a2 = new GameObject("Audio_TinRoof_Drips_Cafe");
            a2.transform.position = new Vector3(-1.3f, 2.7f, 3.2f);
            var src = a2.AddComponent<AudioSource>();
            src.clip = clipTin;
            src.loop = true;
            src.playOnAwake = true;
            src.volume = 0.70f;
            src.spatialBlend = 0.85f;
            src.maxDistance = 12f;
        }

        // 7. Playable First-Person Player looking straight down the wet alley!
        var player = new GameObject("Player_FPS");
        player.transform.position = new Vector3(0.28f, 1.05f, -0.45f);
        player.transform.rotation = Quaternion.identity; // Faces +Z down the alley!
        var cc = player.AddComponent<CharacterController>();
        cc.height = 1.72f;
        cc.radius = 0.28f;
        cc.center = new Vector3(0f, 0f, 0f);
        cc.stepOffset = 0.28f;

        var camGo = new GameObject("Main Camera");
        camGo.tag = "MainCamera";
        camGo.transform.SetParent(player.transform, false);
        camGo.transform.localPosition = new Vector3(0f, 0.58f, 0f);
        var cam = camGo.AddComponent<Camera>();
        cam.fieldOfView = 62f;
        cam.nearClipPlane = 0.06f;
        cam.allowHDR = true;
        camGo.AddComponent<AudioListener>();

        // Handheld Flashlight (toggle with F)
        var flashGo = new GameObject("Flashlight");
        flashGo.transform.SetParent(camGo.transform, false);
        var flash = flashGo.AddComponent<Light>();
        flash.type = LightType.Spot;
        flash.color = new Color(1f, 0.94f, 0.82f);
        flash.intensity = 3.2f;
        flash.range = 16f;
        flash.spotAngle = 48f;
        flash.enabled = false;

        var fps = player.AddComponent<FirstPersonAlleyController>();
        fps.playerCamera = camGo.transform;
        fps.flashlight = flash;
        fps.interactiveEndDoor = endDoor != null ? endDoor.transform : null;
        fps.cafeLights = new[] { lCafeInt, lCafeSign };

        // Save scene & register in Build Settings
        EditorSceneManager.SaveScene(scene, ScenePath);
        EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(ScenePath, true) };
        AssetDatabase.SaveAssets();

        // Frame Scene View camera looking down the wet alley right on open!
        if (SceneView.lastActiveSceneView != null)
        {
            SceneView.lastActiveSceneView.LookAt(new Vector3(0f, 1.6f, 6.5f), Quaternion.Euler(4f, -4f, 0f), 7.5f);
        }
    }
}
